import { ApiError } from './client'

/** A message fit to show the user for anything a request can throw. */
export function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : 'Something went wrong. Please try again.'
}

/** UI-01: a 400's field errors keyed by field name, so each can be shown next to its input. */
export function fieldErrorsOf(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError)) return {}
  return Object.fromEntries(error.fieldErrors.map(({ field, message }) => [field, message]))
}
