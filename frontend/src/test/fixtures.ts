import type { Booking, Event } from '../api/types'

export const alice = { id: 1, name: 'Alice', email: 'alice@example.com', role: 'user' } as const
export const admin = {
  id: 2,
  name: 'Ada Admin',
  email: 'admin@example.com',
  role: 'admin',
} as const

let nextEventId = 100

/** An upcoming event (starts 2027-03-10 19:30 IST) with seats, overridable per test. */
export function makeEvent(overrides: Partial<Event> = {}): Event {
  const id = nextEventId++
  return {
    id,
    code: `EVT-${id}`,
    name: 'Rock Night',
    venue: 'Hard Rock Cafe, Pune',
    category: 'concert',
    starts_at: '2027-03-10T14:00:00Z',
    ticket_price_paise: 150000,
    seats_available: 5,
    ...overrides,
  }
}

let nextBookingId = 500

/** Alice's confirmed booking of 3 tickets for an upcoming event, overridable per test. */
export function makeBooking(overrides: Partial<Booking> = {}): Booking {
  const id = nextBookingId++
  const event = makeEvent()
  return {
    id,
    event_id: event.id,
    user_id: 1,
    tickets: 3,
    unit_price_paise: event.ticket_price_paise,
    total_price_paise: 3 * event.ticket_price_paise,
    status: 'confirmed',
    booked_at: '2027-01-01T10:00:00Z',
    cancelled_at: null,
    event: {
      id: event.id,
      code: event.code,
      name: event.name,
      venue: event.venue,
      category: event.category,
      starts_at: event.starts_at,
    },
    ...overrides,
  }
}
