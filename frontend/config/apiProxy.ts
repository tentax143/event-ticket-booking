const DEFAULT_API_ORIGIN = 'http://localhost:8000'

/** Variables the dev server reads from the environment or a frontend/.env file. */
export type ProxyEnv = Record<string, string | undefined>

/**
 * Where `npm run dev` forwards /api requests: API_PROXY_TARGET, so the app can run against an API
 * on any port, or else uvicorn's default address.
 */
export function apiProxyTarget(env: ProxyEnv): string {
  return env.API_PROXY_TARGET?.trim() || DEFAULT_API_ORIGIN
}
