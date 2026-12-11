import type { Booking, Event } from '../api/types'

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

/**
 * A typed count, if it is a whole number from 1 to `max`; else null. Used for tickets (UI-05, up
 * to the seats left) and for seats to add (UI-07, up to MAX_SEATS).
 */
export function parseCount(text: string, max: number): number | null {
  if (!/^\d+$/.test(text.trim())) return null
  const count = Number(text)
  return count >= 1 && count <= max ? count : null
}

/** UI-06: whether a booking shows a Cancel button: it is confirmed and its event has not started. */
export function canCancel(booking: Booking, now: Date): boolean {
  return booking.status === 'confirmed' && !hasStarted(booking.event.starts_at, now)
}
