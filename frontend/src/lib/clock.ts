import { createContext, useContext } from 'react'

/** "Now" for business rules: the real time in the app, a fixed time in tests (like the API). */
export const ClockContext = createContext<() => Date>(() => new Date())

export function useNow(): Date {
  return useContext(ClockContext)()
}
