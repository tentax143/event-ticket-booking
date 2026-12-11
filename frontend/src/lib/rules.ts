import type { Event } from '../api/types'

/** UI-04: whether the Book button is enabled for `event` at `now`. */
export function canBook(_event: Event, _now: Date): boolean {
  throw new Error('not implemented')
}
