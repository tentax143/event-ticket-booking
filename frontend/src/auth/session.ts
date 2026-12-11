/** Where the access token is kept between page loads (PLAN §8.14: localStorage, no refresh). */
export const TOKEN_STORAGE_KEY = 'etb.token'

export function readToken(): string | null {
  return localStorage.getItem(TOKEN_STORAGE_KEY)
}

export function saveToken(token: string): void {
  localStorage.setItem(TOKEN_STORAGE_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_STORAGE_KEY)
}
