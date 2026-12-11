import { http, HttpResponse } from 'msw'
import { describe, expect, test, vi } from 'vitest'
import { server } from '../test/server'
import { ApiError, createApiClient } from './client'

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

  test('rejects with the error envelope as an ApiError', async () => {
    server.use(
      http.post('/api/events/1/book', () =>
        HttpResponse.json(
          { code: 'INSUFFICIENT_SEATS', detail: 'Only 2 seats are left.' },
          { status: 409 },
        ),
      ),
    )

    const error = await createApiClient()
      .request('POST', '/api/events/1/book', { tickets: 3 })
      .catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({
      status: 409,
      code: 'INSUFFICIENT_SEATS',
      message: 'Only 2 seats are left.',
      fieldErrors: [],
    })
  })

  test('keeps the field errors of a validation error', async () => {
    const errors = [{ field: 'email', message: 'value is not a valid email address' }]
    server.use(
      http.post('/api/auth/register', () =>
        HttpResponse.json(
          { code: 'VALIDATION_ERROR', detail: 'The request is invalid.', errors },
          { status: 400 },
        ),
      ),
    )

    const error = await createApiClient()
      .request('POST', '/api/auth/register', {})
      .catch((caught: unknown) => caught)

    expect(error).toMatchObject({ status: 400, code: 'VALIDATION_ERROR', fieldErrors: errors })
  })

  test('turns an error reply that is not an envelope into a generic ApiError', async () => {
    server.use(
      http.get('/api/events', () => new HttpResponse('Internal Server Error', { status: 500 })),
    )

    const error = await createApiClient()
      .request('GET', '/api/events')
      .catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 500, code: 'UNEXPECTED_ERROR' })
  })

  test('turns a network failure into an ApiError', async () => {
    server.use(http.get('/api/events', () => HttpResponse.error()))

    const error = await createApiClient()
      .request('GET', '/api/events')
      .catch((caught: unknown) => caught)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 0, code: 'NETWORK_ERROR' })
  })

  test('ends the session when the API refuses the token that was sent', async () => {
    const onUnauthorized = vi.fn()
    server.use(
      http.get('/api/events', () =>
        HttpResponse.json(
          { code: 'NOT_AUTHENTICATED', detail: 'The token has expired.' },
          { status: 401 },
        ),
      ),
    )

    const error = await createApiClient({ getToken: () => 'expired', onUnauthorized })
      .request('GET', '/api/events')
      .catch((caught: unknown) => caught)

    expect(onUnauthorized).toHaveBeenCalledOnce()
    expect(error).toMatchObject({ status: 401, code: 'NOT_AUTHENTICATED' })
  })

  test('leaves the session alone when a request without a token gets 401 (a failed login)', async () => {
    const onUnauthorized = vi.fn()
    server.use(
      http.post('/api/auth/login', () =>
        HttpResponse.json(
          { code: 'INVALID_CREDENTIALS', detail: 'Incorrect email or password.' },
          { status: 401 },
        ),
      ),
    )

    const error = await createApiClient({ getToken: () => null, onUnauthorized })
      .request('POST', '/api/auth/login', { email: 'a@example.com', password: 'wrong-pass' })
      .catch((caught: unknown) => caught)

    expect(onUnauthorized).not.toHaveBeenCalled()
    expect(error).toMatchObject({ status: 401, code: 'INVALID_CREDENTIALS' })
  })
})
