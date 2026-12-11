import { describe, expect, test } from 'vitest'
import { makeBooking, makeEvent } from '../test/fixtures'
import { canBook, canCancel } from './rules'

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

describe('UI-06: canCancel', () => {
  const event = makeBooking().event

  test('is true for a confirmed booking whose event has not started', () => {
    const booking = makeBooking({ status: 'confirmed', event: { ...event, starts_at: startsAt } })
    expect(canCancel(booking, new Date('2027-03-10T13:59:59Z'))).toBe(true)
  })

  test('is false for a booking that is already cancelled', () => {
    const booking = makeBooking({ status: 'cancelled', event: { ...event, starts_at: startsAt } })
    expect(canCancel(booking, new Date('2027-01-01T12:00:00Z'))).toBe(false)
  })

  test('is false from the moment the event starts', () => {
    const booking = makeBooking({ status: 'confirmed', event: { ...event, starts_at: startsAt } })
    expect(canCancel(booking, new Date(startsAt))).toBe(false)
  })
})
