import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { alice } from '../../test/fixtures'
import { renderApp, storedToken } from '../../test/render'
import { server } from '../../test/server'

async function register(name: string, email: string, password: string) {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Name'), name)
  await user.type(screen.getByLabelText('Email'), email)
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Create account' }))
}

describe('UI-01: register page', () => {
  test('creates the account, logs in and opens the dashboard', async () => {
    let registered: unknown = null
    server.use(
      http.post('/api/auth/register', async ({ request }) => {
        registered = await request.json()
        return HttpResponse.json(alice, { status: 201 })
      }),
      http.post('/api/auth/login', () =>
        HttpResponse.json({ access_token: 'token-1', token_type: 'bearer', user: alice }),
      ),
    )
    renderApp('/register')

    await register('Alice', 'alice@example.com', 'correct-horse')

    expect(await screen.findByRole('heading', { name: 'Upcoming events' })).toBeInTheDocument()
    expect(registered).toEqual({
      name: 'Alice',
      email: 'alice@example.com',
      password: 'correct-horse',
    })
    expect(storedToken()).toBe('token-1')
  })

  test('shows each validation error next to its field', async () => {
    server.use(
      http.post('/api/auth/register', () =>
        HttpResponse.json(
          {
            code: 'VALIDATION_ERROR',
            detail: 'name: …; password: …',
            errors: [
              { field: 'name', message: 'String should have at least 1 character' },
              { field: 'password', message: 'String should have at least 8 characters' },
            ],
          },
          { status: 400 },
        ),
      ),
    )
    renderApp('/register')

    await register(' ', 'alice@example.com', 'short')

    expect(await screen.findByLabelText('Password')).toHaveAccessibleDescription(
      'String should have at least 8 characters',
    )
    expect(screen.getByLabelText('Name')).toHaveAccessibleDescription(
      'String should have at least 1 character',
    )
    expect(screen.getByLabelText('Email')).not.toHaveAccessibleDescription()
  })

  test('shows EMAIL_TAKEN at the email field', async () => {
    server.use(
      http.post('/api/auth/register', () =>
        HttpResponse.json(
          { code: 'EMAIL_TAKEN', detail: 'An account with this email already exists.' },
          { status: 409 },
        ),
      ),
    )
    renderApp('/register')

    await register('Alice', 'alice@example.com', 'correct-horse')

    expect(await screen.findByLabelText('Email')).toHaveAccessibleDescription(
      'An account with this email already exists.',
    )
    expect(storedToken()).toBeNull()
  })
})
