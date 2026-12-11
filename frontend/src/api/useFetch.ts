import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { messageOf } from './errors'

export type FetchState<T> =
  { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

/** GETs `path` with the session's client whenever the path changes, or on reload(). */
export function useFetch<T>(path: string) {
  const { api } = useAuth()
  const [state, setState] = useState<FetchState<T>>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let current = true
    api
      .request<T>('GET', path)
      .then((data) => current && setState({ status: 'ready', data }))
      .catch(
        (error: unknown) => current && setState({ status: 'error', message: messageOf(error) }),
      )
    return () => {
      current = false
    }
  }, [api, path, attempt])

  const reload = useCallback(() => {
    setState({ status: 'loading' })
    setAttempt((count) => count + 1)
  }, [])

  return { state, reload }
}
