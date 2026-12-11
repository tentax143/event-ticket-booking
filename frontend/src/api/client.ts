export type HttpMethod = 'GET' | 'POST' | 'PUT' | 'DELETE'

export type ApiClientOptions = {
  /** Where the API lives; empty means the page's own origin (the dev proxy, or a rewrite). */
  baseUrl?: string
}

export type ApiClient = {
  request<T>(method: HttpMethod, path: string, body?: unknown): Promise<T>
}

export function createApiClient(_options: ApiClientOptions = {}): ApiClient {
  return {
    request() {
      throw new Error('not implemented')
    },
  }
}
