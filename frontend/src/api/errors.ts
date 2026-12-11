import { ApiError } from './client'

/** A message fit to show the user for anything a request can throw. */
export function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.'
}
