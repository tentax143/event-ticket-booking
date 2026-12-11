import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { createApiClient } from '../api/client'
import type { TokenResponse, User } from '../api/types'
import { clearToken, readToken, saveToken } from './session'
import { AuthContext } from './useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [restoring, setRestoring] = useState(() => readToken() !== null)

  const api = useMemo(
    () =>
      createApiClient({
        baseUrl: import.meta.env.VITE_API_URL,
        getToken: readToken,
        // UI-08: a token the API refuses (expired, or signed with another secret) ends the
        // session; ProtectedRoute then sends the visitor to the login page.
        onUnauthorized: () => {
          clearToken()
          setUser(null)
        },
      }),
    [],
  )

  useEffect(() => {
    if (!readToken()) return
    let current = true
    api
      .request<User>('GET', '/api/auth/me')
      .then((me) => current && setUser(me))
      .catch(() => {})
      .finally(() => current && setRestoring(false))
    return () => {
      current = false
    }
  }, [api])

  const login = useCallback(
    async (email: string, password: string) => {
      const reply = await api.request<TokenResponse>('POST', '/api/auth/login', {
        email,
        password,
      })
      saveToken(reply.access_token)
      setUser(reply.user)
    },
    [api],
  )

  const register = useCallback(
    async (name: string, email: string, password: string) => {
      await api.request<User>('POST', '/api/auth/register', { name, email, password })
      await login(email, password)
    },
    [api, login],
  )

  const logout = useCallback(() => {
    clearToken()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, restoring, api, login, register, logout }),
    [user, restoring, api, login, register, logout],
  )
  return <AuthContext value={value}>{children}</AuthContext>
}
