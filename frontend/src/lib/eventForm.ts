import { CATEGORIES, type Category, type Event } from '../api/types'
import { rupeesToPaise } from './money'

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

export const EMPTY_EVENT_FORM: EventFormValues = {
  code: '',
  name: '',
  venue: '',
  category: '',
  startsAt: '',
  price: '',
  seats: '',
}

/** Which form field each API field name belongs to, for showing a 400's errors in place. */
export const FORM_FIELD_OF: Record<string, keyof EventFormValues> = {
  code: 'code',
  name: 'name',
  venue: 'venue',
  category: 'category',
  starts_at: 'startsAt',
  ticket_price_paise: 'price',
  seats_available: 'seats',
}

// The API's bounds (backend app/core/limits.py).
const MAX_SEATS = 100_000
const MAX_PRICE_PAISE = 10_000_000
const MAX_YEARS_AHEAD = 5
const MAX_TEXT = 200
const CODE = /^[A-Za-z0-9][A-Za-z0-9-]{2,19}$/
const LOCAL_DATETIME = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/

/** A datetime-local value as the instant it means in the admin's zone, or null. */
function localInstant(value: string): Date | null {
  const match = LOCAL_DATETIME.exec(value)
  if (!match) return null
  const [year, month, day, hour, minute] = match.slice(1).map(Number)
  return new Date(year, month - 1, day, hour, minute)
}

/** The latest allowed start: the same UTC calendar moment MAX_YEARS_AHEAD years on. */
function latestStart(now: Date): Date {
  const latest = new Date(now)
  latest.setUTCFullYear(now.getUTCFullYear() + MAX_YEARS_AHEAD)
  return latest
}

function startError(startsAt: Date | null, now: Date): string | undefined {
  if (!startsAt) return 'Choose a date and time.'
  if (startsAt <= now) return 'Must be after the current time.'
  if (startsAt > latestStart(now)) return `Must be at most ${MAX_YEARS_AHEAD} years ahead.`
}

/**
 * UI-07: the API's create/update rules (EVT-02, EVT-03), checked before sending so mistakes show
 * at once. The API still has the last word: its 400s and 409s are shown on the form too.
 */
export function validateEvent(
  values: EventFormValues,
  now: Date,
  { withSeats }: { withSeats: boolean },
): { errors: EventFormErrors; payload: EventPayload | null } {
  const code = values.code.trim()
  const name = values.name.trim()
  const venue = values.venue.trim()
  const startsAt = localInstant(values.startsAt)
  const price = rupeesToPaise(values.price)
  const seats = /^\d+$/.test(values.seats.trim()) ? Number(values.seats) : null

  const errors: EventFormErrors = {}
  if (!CODE.test(code)) {
    errors.code = 'Use 3 to 20 letters, digits or hyphens, not starting with a hyphen.'
  }
  if (!name || name.length > MAX_TEXT) errors.name = 'Enter a name of at most 200 characters.'
  if (!venue || venue.length > MAX_TEXT) errors.venue = 'Enter a venue of at most 200 characters.'
  if (!(CATEGORIES as readonly string[]).includes(values.category)) {
    errors.category = 'Choose a category.'
  }
  const startProblem = startError(startsAt, now)
  if (startProblem) errors.startsAt = startProblem
  if (price === null || price > MAX_PRICE_PAISE) {
    errors.price = 'Enter a price from ₹0 to ₹1,00,000, with at most 2 decimals.'
  }
  if (withSeats && (seats === null || seats > MAX_SEATS)) {
    errors.seats = 'Enter a whole number of seats from 0 to 1,00,000.'
  }
  if (Object.keys(errors).length > 0) return { errors, payload: null }

  return {
    errors,
    payload: {
      code: code.toUpperCase(),
      name,
      venue,
      category: values.category as Category,
      starts_at: startsAt!.toISOString(),
      ticket_price_paise: price!,
      ...(withSeats && { seats_available: seats! }),
    },
  }
}

const pad = (value: number) => String(value).padStart(2, '0')

/** UI-07: an event as edit-form values: its start in local time, its price in rupees. */
export function eventToForm(event: Event): EventFormValues {
  const start = new Date(event.starts_at)
  const paise = event.ticket_price_paise
  return {
    code: event.code,
    name: event.name,
    venue: event.venue,
    category: event.category,
    startsAt: `${start.getFullYear()}-${pad(start.getMonth() + 1)}-${pad(start.getDate())}T${pad(start.getHours())}:${pad(start.getMinutes())}`,
    price: `${Math.floor(paise / 100)}${paise % 100 ? `.${pad(paise % 100)}` : ''}`,
    seats: String(event.seats_available),
  }
}
