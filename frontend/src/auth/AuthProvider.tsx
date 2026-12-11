import { useCallback, useMemo, useState, type ReactNode } from 'react'
import { createApiClient } from '../api/client'
import type { TokenResponse, User } from '../api/types'
import { readToken, saveToken } from './session'
import { AuthContext } from './useAuth'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const api = useMemo(
    () => createApiClient({ baseUrl: import.meta.env.VITE_API_URL, getToken: readToken }),
    [],
  )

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

  const value = useMemo(() => ({ user, api, login }), [user, api, login])
  return <AuthContext value={value}>{children}</AuthContext>
}
