import { describe, expect, test } from 'vitest'
import { dayRange, NO_FILTERS, searchQuery } from './search'

// Tests run in IST (UTC+05:30), so local midnight is 18:30 UTC the day before.
describe('UI-03: dayRange', () => {
  test('runs from the start of the first day to the start of the day after the last', () => {
    expect(dayRange('2027-03-10', '2027-03-12')).toEqual({
      date_from: '2027-03-09T18:30:00.000Z',
      date_to: '2027-03-12T18:30:00.000Z',
    })
  })

  test('crosses a month end for the day after the last day', () => {
    expect(dayRange('', '2027-02-28')).toEqual({ date_to: '2027-02-28T18:30:00.000Z' })
  })

  test('leaves out a bound that was not chosen', () => {
    expect(dayRange('2027-03-10', '')).toEqual({ date_from: '2027-03-09T18:30:00.000Z' })
    expect(dayRange('', '')).toEqual({})
  })
})

describe('UI-03: searchQuery', () => {
  test('is empty when no filter is filled in, spaces included', () => {
    expect(searchQuery(NO_FILTERS)).toBe('')
    expect(searchQuery({ ...NO_FILTERS, name: '   ', priceMin: ' ' })).toBe('')
  })

  test('sends only the filled filters, trimmed, with days as instants and rupees as paise', () => {
    const query = searchQuery({
      ...NO_FILTERS,
      name: ' rock ',
      category: 'concert',
      dateFrom: '2027-03-10',
      priceMax: '1500',
    })

    expect(Object.fromEntries(new URLSearchParams(query))).toEqual({
      name: 'rock',
      category: 'concert',
      date_from: '2027-03-09T18:30:00.000Z',
      price_max: '150000',
    })
  })
})
