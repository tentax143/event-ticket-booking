import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { alice } from '../test/fixtures'
import { renderApp, storedToken } from '../test/render'
import { server } from '../test/server'

describe('UI-08: protected pages and the stored session', () => {
  test('sends a visitor without a session to the login page', async () => {
    renderApp('/')

    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  })

  test('restores the session from a stored token through /auth/me', async () => {
    let authorization: string | null = null
    server.use(
      http.get('/api/auth/me', ({ request }) => {
        authorization = request.headers.get('Authorization')
        return HttpResponse.json(alice)
      }),
    )

    renderApp('/', { token: 'token-1' })

    expect(await screen.findByRole('heading', { name: 'Upcoming events' })).toBeInTheDocument()
    expect(screen.getByText('Alice')).toBeInTheDocument()
    expect(authorization).toBe('Bearer token-1')
  })

  test('clears a token the API refuses and shows the login page', async () => {
    server.use(
      http.get('/api/auth/me', () =>
        HttpResponse.json(
          { code: 'NOT_AUTHENTICATED', detail: 'The token has expired.' },
          { status: 401 },
        ),
      ),
    )

    renderApp('/', { token: 'expired' })

    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
    expect(storedToken()).toBeNull()
  })

  test('ends the session when any later request is refused with 401', async () => {
    server.use(
      http.get('/api/auth/me', () => HttpResponse.json(alice)),
      http.get('/api/events', () =>
        HttpResponse.json(
          { code: 'NOT_AUTHENTICATED', detail: 'The token has expired.' },
          { status: 401 },
        ),
      ),
    )

    renderApp('/', { token: 'expires-mid-session' })

    expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
    expect(storedToken()).toBeNull()
  })
})
