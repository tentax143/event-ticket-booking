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
}

export type ApiClient = {
  request<T>(method: HttpMethod, path: string, body?: unknown): Promise<T>
}

export function createApiClient({
  baseUrl = '',
  getToken = () => null,
}: ApiClientOptions = {}): ApiClient {
  return {
    async request<T>(method: HttpMethod, path: string, body?: unknown): Promise<T> {
      // Node's fetch (used in tests) refuses relative URLs, so always resolve to an absolute one.
      const url = new URL(path, baseUrl || window.location.origin)
      const headers: Record<string, string> = { 'Content-Type': 'application/json' }
      const token = getToken()
      if (token) headers.Authorization = `Bearer ${token}`
      const response = await fetch(url, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
      })
      if (response.status === 204) return undefined as T
      return (await response.json()) as T
    },
  }
}
