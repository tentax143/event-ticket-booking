import { describe, expect, test } from 'vitest'
import { validateEvent, type EventFormValues } from './eventForm'

const NOW = new Date('2027-01-01T12:00:00Z')
const valid: EventFormValues = {
  code: ' rock-1 ',
  name: ' Rock Night ',
  venue: ' Hard Rock Cafe ',
  category: 'concert',
  startsAt: '2027-03-10T19:30', // IST, the zone tests run in
  price: '1500.50',
  seats: '100',
}

describe('UI-07: validateEvent applies the API rules before sending', () => {
  test('turns valid values into the create payload: trimmed, local time as UTC, paise', () => {
    expect(validateEvent(valid, NOW, { withSeats: true })).toEqual({
      errors: {},
      payload: {
        code: 'ROCK-1',
        name: 'Rock Night',
        venue: 'Hard Rock Cafe',
        category: 'concert',
        starts_at: '2027-03-10T14:00:00.000Z',
        ticket_price_paise: 150050,
        seats_available: 100,
      },
    })
  })

  test('leaves seats out of the update payload', () => {
    const { payload } = validateEvent({ ...valid, seats: '' }, NOW, { withSeats: false })
    expect(payload).not.toHaveProperty('seats_available')
  })

  test('accepts the bounds: 0 seats, price 0 and ₹1,00,000, a start exactly 5 years ahead', () => {
    for (const values of [
      { ...valid, seats: '0', price: '0' },
      { ...valid, seats: '100000', price: '100000' },
      { ...valid, startsAt: '2032-01-01T17:30' },
    ]) {
      expect(validateEvent(values, NOW, { withSeats: true }).errors).toEqual({})
    }
  })

  test.each<[keyof EventFormValues, string, string]>([
    ['code', 'ab', 'Use 3 to 20 letters, digits or hyphens, not starting with a hyphen.'],
    ['code', '-rock', 'Use 3 to 20 letters, digits or hyphens, not starting with a hyphen.'],
    ['code', 'a'.repeat(21), 'Use 3 to 20 letters, digits or hyphens, not starting with a hyphen.'],
    ['name', '   ', 'Enter a name of at most 200 characters.'],
    ['name', 'x'.repeat(201), 'Enter a name of at most 200 characters.'],
    ['venue', '', 'Enter a venue of at most 200 characters.'],
    ['category', '', 'Choose a category.'],
    ['startsAt', '', 'Choose a date and time.'],
    ['startsAt', '2027-01-01T17:30', 'Must be after the current time.'],
    ['startsAt', '2032-01-01T17:31', 'Must be at most 5 years ahead.'],
    ['price', '100000.01', 'Enter a price from ₹0 to ₹1,00,000, with at most 2 decimals.'],
    ['price', '1.234', 'Enter a price from ₹0 to ₹1,00,000, with at most 2 decimals.'],
    ['seats', '100001', 'Enter a whole number of seats from 0 to 1,00,000.'],
    ['seats', '2.5', 'Enter a whole number of seats from 0 to 1,00,000.'],
    ['seats', '', 'Enter a whole number of seats from 0 to 1,00,000.'],
  ])('refuses %s %j: %s', (field, value, message) => {
    const result = validateEvent({ ...valid, [field]: value }, NOW, { withSeats: true })

    expect(result.errors).toEqual({ [field]: message })
    expect(result.payload).toBeNull()
  })
})
