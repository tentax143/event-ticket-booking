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
