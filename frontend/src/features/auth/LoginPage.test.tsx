import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { alice } from '../../test/fixtures'
import { renderApp, storedToken } from '../../test/render'
import { server } from '../../test/server'

async function logIn(email: string, password: string) {
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Email'), email)
  await user.type(screen.getByLabelText('Password'), password)
  await user.click(screen.getByRole('button', { name: 'Log in' }))
}

describe('UI-01: login page', () => {
  test('logs in, keeps the token and opens the dashboard', async () => {
    let sent: unknown = null
    server.use(
      http.post('/api/auth/login', async ({ request }) => {
        sent = await request.json()
        return HttpResponse.json({ access_token: 'token-1', token_type: 'bearer', user: alice })
      }),
    )
    renderApp('/login')

    await logIn('alice@example.com', 'correct-horse')

    expect(await screen.findByRole('heading', { name: 'Upcoming events' })).toBeInTheDocument()
    expect(screen.getByText('Alice')).toBeInTheDocument()
    expect(sent).toEqual({ email: 'alice@example.com', password: 'correct-horse' })
    expect(storedToken()).toBe('token-1')
  })

  test('shows INVALID_CREDENTIALS clearly and stays on the login page', async () => {
    server.use(
      http.post('/api/auth/login', () =>
        HttpResponse.json(
          { code: 'INVALID_CREDENTIALS', detail: 'Incorrect email or password.' },
          { status: 401 },
        ),
      ),
    )
    renderApp('/login')

    await logIn('alice@example.com', 'wrong-password')

    expect(await screen.findByRole('alert')).toHaveTextContent('Incorrect email or password.')
    expect(screen.getByRole('heading', { name: 'Log in' })).toBeInTheDocument()
    expect(storedToken()).toBeNull()
  })
})
