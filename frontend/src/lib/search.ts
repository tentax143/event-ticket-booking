import { rupeesToPaise } from './money'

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

/** Local midnight at the start of a "YYYY-MM-DD" day, `days` days later, as a UTC instant. */
function startOfLocalDay(day: string, days = 0): string {
  const [year, month, date] = day.split('-').map(Number)
  return new Date(year, month - 1, date + days).toISOString()
}

/**
 * UI-03/SRCH-04: chosen local days ("YYYY-MM-DD") as the half-open instant range: from the start
 * of the first day to the start of the day after the last, so an event at 23:30 on the last day
 * is included.
 */
export function dayRange(from: string, to: string): { date_from?: string; date_to?: string } {
  return {
    ...(from && { date_from: startOfLocalDay(from) }),
    ...(to && { date_to: startOfLocalDay(to, 1) }),
  }
}

/** UI-03: the query string for GET /api/events/search, with only the filters filled in. */
export function searchQuery(filters: EventFilters): string {
  const params = new URLSearchParams()
  const text = { name: filters.name.trim(), venue: filters.venue.trim() }
  for (const [key, value] of Object.entries(text)) if (value) params.set(key, value)
  if (filters.category) params.set('category', filters.category)
  for (const [key, value] of Object.entries(dayRange(filters.dateFrom, filters.dateTo))) {
    params.set(key, value)
  }
  const prices = { price_min: filters.priceMin, price_max: filters.priceMax }
  for (const [key, value] of Object.entries(prices)) {
    const paise = rupeesToPaise(value)
    if (paise !== null) params.set(key, String(paise))
  }
  return params.toString()
}
