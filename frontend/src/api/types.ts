/** Response bodies of the API (backend app/schemas). Times are ISO-8601 strings in UTC. */

export type Role = 'user' | 'admin'

export type User = { id: number; name: string; email: string; role: Role }

export type TokenResponse = { access_token: string; token_type: 'bearer'; user: User }
