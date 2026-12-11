import type { Category } from '../api/types'

/** The admin event form as typed: everything is text until it is validated. */
export type EventFormValues = {
  code: string
  name: string
  venue: string
  category: string
  /** A datetime-local value, "YYYY-MM-DDTHH:mm", in the admin's local time. */
  startsAt: string
  /** Rupees, e.g. "1500.50". */
  price: string
  seats: string
}

/** The body of POST /api/events (with seats) or PUT /api/events/{id} (without). */
export type EventPayload = {
  code: string
  name: string
  venue: string
  category: Category
  starts_at: string
  ticket_price_paise: number
  seats_available?: number
}

export type EventFormErrors = Partial<Record<keyof EventFormValues, string>>

/** UI-07: the API's create/update rules, checked before sending. */
export function validateEvent(
  _values: EventFormValues,
  _now: Date,
  _options: { withSeats: boolean },
): { errors: EventFormErrors; payload: EventPayload | null } {
  throw new Error('not implemented')
}
