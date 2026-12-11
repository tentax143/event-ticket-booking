import type { Event } from '../api/types'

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
