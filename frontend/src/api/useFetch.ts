import { useCallback, useEffect, useState } from 'react'
import { useAuth } from '../auth/useAuth'
import { messageOf } from './errors'

export type FetchState<T> =
  { status: 'loading' } | { status: 'error'; message: string } | { status: 'ready'; data: T }

/** GETs `path` with the session's client whenever the path changes, or on reload(). */
export function useFetch<T>(path: string) {
  const { api } = useAuth()
  const [attempt, setAttempt] = useState(0)
  // Each reply is kept with the request it answers, so a new path or a reload shows as loading
  // until its own reply arrives, instead of showing the previous data.
  const key = `${attempt}:${path}`
  const [result, setResult] = useState<{ key: string; state: FetchState<T> } | null>(null)

  useEffect(() => {
    let current = true
    const settle = (state: FetchState<T>) => current && setResult({ key, state })
    api
      .request<T>('GET', path)
      .then((data) => settle({ status: 'ready', data }))
      .catch((error: unknown) => settle({ status: 'error', message: messageOf(error) }))
    return () => {
      current = false
    }
  }, [api, path, key])

  const reload = useCallback(() => setAttempt((count) => count + 1), [])
  /** Changes loaded data in place, e.g. after an action whose effect is known. */
  const update = useCallback((change: (data: T) => T) => {
    setResult((latest) =>
      latest?.state.status === 'ready'
        ? { key: latest.key, state: { status: 'ready', data: change(latest.state.data) } }
        : latest,
    )
  }, [])
  const state: FetchState<T> = result?.key === key ? result.state : { status: 'loading' }
  return { state, reload, update }
}
