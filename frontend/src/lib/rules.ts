import type { Event } from '../api/types'

/** Whether an event has started at `now`; the start instant itself counts as started. */
export function hasStarted(startsAt: string, now: Date): boolean {
  return now.getTime() >= new Date(startsAt).getTime()
}

/**
 * UI-04: whether the Book button is enabled: seats are left and the event has not started.
 * The API decides in the end (the list can be stale), so a 409 is still handled.
 */
export function canBook(event: Event, now: Date): boolean {
  return event.seats_available > 0 && !hasStarted(event.starts_at, now)
}
