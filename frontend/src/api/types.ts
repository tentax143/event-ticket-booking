/** Response bodies of the API (backend app/schemas). Times are ISO-8601 strings in UTC. */

export type Role = 'user' | 'admin'

export type User = { id: number; name: string; email: string; role: Role }

export type TokenResponse = { access_token: string; token_type: 'bearer'; user: User }

export const CATEGORIES = ['concert', 'conference', 'sports', 'theatre', 'other'] as const

export type Category = (typeof CATEGORIES)[number]

export type Event = {
  id: number
  code: string
  name: string
  venue: string
  category: Category
  starts_at: string
  ticket_price_paise: number
  seats_available: number
}

export type BookingStatus = 'confirmed' | 'cancelled'

/** The event a booking is for, as embedded in the booking (MY-03). */
export type EventSummary = Pick<Event, 'id' | 'code' | 'name' | 'venue' | 'category' | 'starts_at'>

export type Booking = {
  id: number
  event_id: number
  user_id: number
  tickets: number
  unit_price_paise: number
  total_price_paise: number
  status: BookingStatus
  booked_at: string
  cancelled_at: string | null
  event: EventSummary
}
