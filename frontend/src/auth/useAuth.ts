import { createContext, useContext } from 'react'
import type { ApiClient } from '../api/client'
import type { User } from '../api/types'

export type Auth = {
  /** The logged-in user, or null. */
  user: User | null
  /** True while a stored token is being checked with /auth/me. */
  restoring: boolean
  api: ApiClient
  login(email: string, password: string): Promise<void>
  /** Creates a normal user account, then logs into it. */
  register(name: string, email: string, password: string): Promise<void>
  /** Forgets the token; ProtectedRoute then shows the login page. */
  logout(): void
}

export const AuthContext = createContext<Auth | null>(null)

/** The session and the API client that goes with it. */
export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth must be used inside <AuthProvider>')
  return auth
}
