/** One field-level problem from a 400 VALIDATION_ERROR envelope. */
export type FieldError = { field: string; message: string }

/** A refused or failed request: the API's error envelope, or a generic stand-in for it. */
export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly fieldErrors: FieldError[]

  constructor(status: number, code: string, message: string, fieldErrors: FieldError[] = []) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fieldErrors = fieldErrors
  }
}

export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'DELETE'

export type ApiClientOptions = {
  /** Where the API lives; empty means the page's own origin (the dev proxy, or a rewrite). */
  baseUrl?: string
  /** The current session's access token, or null when nobody is logged in. */
  getToken?: () => string | null
  /** Called when the API refuses the session's token (expired or invalid). */
  onUnauthorized?: () => void
}

export type ApiClient = {
  request<T>(method: HttpMethod, path: string, body?: unknown): Promise<T>
}

export function createApiClient({
  baseUrl = '',
  getToken = () => null,
  onUnauthorized = () => {},
}: ApiClientOptions = {}): ApiClient {
  return {
    async request<T>(method: HttpMethod, path: string, body?: unknown): Promise<T> {
      // Node's fetch (used in tests) refuses relative URLs, so always resolve to an absolute one.
      const url = new URL(path, baseUrl || window.location.origin)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      const token = getToken()
      if (token) headers.Authorization = `Bearer ${token}`
      let response: Response
      try {
        response = await fetch(url, {
          method,
          headers,
          body: body === undefined ? undefined : JSON.stringify(body),
        })
      } catch {
        throw new ApiError(0, 'NETWORK_ERROR', 'Could not reach the server. Please try again.')
      }
      // Only a refused token ends the session; a 401 to a login attempt is just a wrong password.
      if (response.status === 401 && token) onUnauthorized()
      if (!response.ok) throw await toApiError(response)
      if (response.status === 204) return undefined as T
      return (await response.json()) as T
    },
  }
}

/** The reply's error envelope as an ApiError, or a generic one when the body is not an envelope. */
async function toApiError(response: Response): Promise<ApiError> {
  const envelope: unknown = await response.json().catch(() => null)
  if (isEnvelope(envelope)) {
    return new ApiError(response.status, envelope.code, envelope.detail, envelope.errors ?? [])
  }
  return new ApiError(
    response.status,
    'UNEXPECTED_ERROR',
    'Something went wrong. Please try again.',
  )
}

type ErrorEnvelope = { code: string; detail: string; errors?: FieldError[] }

function isEnvelope(value: unknown): value is ErrorEnvelope {
  return (
    typeof value === 'object' &&
    value !== null &&
    typeof (value as ErrorEnvelope).code === 'string' &&
    typeof (value as ErrorEnvelope).detail === 'string'
  )
}
