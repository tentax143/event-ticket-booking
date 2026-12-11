import { describe, expect, test } from 'vitest'
import { formatDateTime, formatMoney } from './format'

describe('formatMoney', () => {
  test.each([
    [0, '₹0.00'],
    [150050, '₹1,500.50'],
    [10000000, '₹1,00,000.00'],
  ])('shows %i paise as %s', (paise, expected) => {
    expect(formatMoney(paise)).toBe(expected)
  })
})

describe('UI-02: formatDateTime', () => {
  test('shows a UTC instant in local time (tests run in IST, UTC+05:30)', () => {
    expect(formatDateTime('2027-03-10T14:00:00Z')).toBe('Wed, 10 Mar 2027, 7:30 pm')
  })
})
