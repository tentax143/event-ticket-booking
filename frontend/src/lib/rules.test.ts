import { describe, expect, test } from 'vitest'
import { makeEvent } from '../test/fixtures'
import { canBook } from './rules'

const startsAt = '2027-03-10T14:00:00Z'

describe('UI-04: canBook', () => {
  test('is true for an event with seats that has not started', () => {
    const event = makeEvent({ starts_at: startsAt, seats_available: 1 })
    expect(canBook(event, new Date('2027-03-10T13:59:59Z'))).toBe(true)
  })

  test('is false for a sold-out event', () => {
    const event = makeEvent({ starts_at: startsAt, seats_available: 0 })
    expect(canBook(event, new Date('2027-01-01T12:00:00Z'))).toBe(false)
  })

  test('is false from the moment the event starts (the start itself counts as started)', () => {
    const event = makeEvent({ starts_at: startsAt, seats_available: 5 })
    expect(canBook(event, new Date(startsAt))).toBe(false)
    expect(canBook(event, new Date('2027-03-10T15:00:00Z'))).toBe(false)
  })
})
