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

/** UI-05: a typed ticket count, if it is a whole number from 1 to the seats left; else null. */
export function parseTickets(text: string, seatsAvailable: number): number | null {
  if (!/^\d+$/.test(text.trim())) return null
  const tickets = Number(text)
  return tickets >= 1 && tickets <= seatsAvailable ? tickets : null
}

/** UI-06: whether a booking shows a Cancel button: it is confirmed and its event has not started. */
export function canCancel(booking: Booking, now: Date): boolean {
  return booking.status === 'confirmed' && !hasStarted(booking.event.starts_at, now)
}
