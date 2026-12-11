import { render } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router'
import App from '../App'
import type { User } from '../api/types'
import { TOKEN_STORAGE_KEY } from '../auth/session'
import { ClockContext } from '../lib/clock'
import { alice } from './fixtures'
import { server } from './server'

/** The fixed "now" of every test unless it says otherwise (the backend tests use the same). */
export const NOW = new Date('2027-01-01T12:00:00Z')

type Options = { token?: string; now?: Date }

/** Renders the whole app at `path`, optionally with a token already stored (a returning user). */
export function renderApp(path: string, { token, now = NOW }: Options = {}) {
  if (token) localStorage.setItem(TOKEN_STORAGE_KEY, token)
  return render(
    <ClockContext value={() => now}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </ClockContext>,
  )
}

export function storedToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY)
}

/** Renders the app at `path` for a returning, logged-in `user` (Alice by default). */
export function renderLoggedIn(
  path: string,
  { user = alice, now = NOW }: { user?: User; now?: Date } = {},
) {
  server.use(http.get('/api/auth/me', () => HttpResponse.json(user)))
  return renderApp(path, { token: `token-${user.id}`, now })
}
