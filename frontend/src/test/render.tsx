import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import App from '../App'
import { TOKEN_STORAGE_KEY } from '../auth/session'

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
