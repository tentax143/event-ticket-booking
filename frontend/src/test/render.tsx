import { render } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { MemoryRouter } from 'react-router'
import App from '../App'
import type { User } from '../api/types'
import { TOKEN_STORAGE_KEY } from '../auth/session'
import { alice } from './fixtures'
import { server } from './server'

/** Renders the whole app at `path`, optionally with a token already stored (a returning user). */
export function renderApp(path: string, { token }: { token?: string } = {}) {
  if (token) localStorage.setItem(TOKEN_STORAGE_KEY, token)
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>,
  )
}

export function storedToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY)
}

/** Renders the app at `path` for a returning, logged-in `user` (Alice by default). */
export function renderLoggedIn(path: string, user: User = alice) {
  server.use(http.get('/api/auth/me', () => HttpResponse.json(user)))
  return renderApp(path, { token: `token-${user.id}` })
}
