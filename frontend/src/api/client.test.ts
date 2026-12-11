import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { server } from '../test/server'
import { createApiClient } from './client'

describe('UI-08: the API client', () => {
  test('sends the body as JSON with Content-Type application/json and returns the parsed reply', async () => {
    let contentType: string | null = null
    let received: unknown = null
    server.use(
      http.post('/api/things', async ({ request }) => {
        contentType = request.headers.get('Content-Type')
        received = await request.json()
        return HttpResponse.json({ id: 1, name: 'Rock night' }, { status: 201 })
      }),
    )

    const reply = await createApiClient().request('POST', '/api/things', { name: 'Rock night' })

    expect(contentType).toBe('application/json')
    expect(received).toEqual({ name: 'Rock night' })
    expect(reply).toEqual({ id: 1, name: 'Rock night' })
  })

  test('resolves to undefined for 204 No Content instead of parsing an empty body', async () => {
    server.use(http.delete('/api/things/1', () => new HttpResponse(null, { status: 204 })))

    await expect(createApiClient().request('DELETE', '/api/things/1')).resolves.toBeUndefined()
  })

  test('sends the session token as a bearer token', async () => {
    let authorization: string | null = null
    server.use(
      http.get('/api/auth/me', ({ request }) => {
        authorization = request.headers.get('Authorization')
        return HttpResponse.json({ id: 1 })
      }),
    )

    await createApiClient({ getToken: () => 'token-123' }).request('GET', '/api/auth/me')

    expect(authorization).toBe('Bearer token-123')
  })

  test('sends no Authorization header when there is no session', async () => {
    let authorization: string | null = 'unset'
    server.use(
      http.get('/api/auth/me', ({ request }) => {
        authorization = request.headers.get('Authorization')
        return HttpResponse.json({ id: 1 })
      }),
    )

    await createApiClient({ getToken: () => null }).request('GET', '/api/auth/me')

    expect(authorization).toBeNull()
  })
})
