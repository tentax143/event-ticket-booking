/** What the filter form holds: everything as typed, so blank means "not used". */
export type EventFilters = {
  name: string
  venue: string
  category: string
  dateFrom: string
  dateTo: string
  priceMin: string
  priceMax: string
}

export const NO_FILTERS: EventFilters = {
  name: '',
  venue: '',
  category: '',
  dateFrom: '',
  dateTo: '',
  priceMin: '',
  priceMax: '',
}

/** UI-03/SRCH-04: chosen local days ("YYYY-MM-DD") as the half-open instant range. */
export function dayRange(_from: string, _to: string): { date_from?: string; date_to?: string } {
  throw new Error('not implemented')
}

/** UI-03: the query string for GET /api/events/search, with only the filters filled in. */
export function searchQuery(_filters: EventFilters): string {
  throw new Error('not implemented')
}
