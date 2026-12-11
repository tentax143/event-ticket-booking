import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { Booking } from '../../api/types'
import { makeBooking } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function cardFor(booking: Booking, now?: Date) {
  server.use(http.get('/api/bookings/me', () => HttpResponse.json([booking])))
  renderLoggedIn('/bookings', { now })
  return screen.findByRole('article', { name: booking.event.name })
}

describe('UI-06: the Cancel button', () => {
  test('appears on a confirmed booking whose event has not started', async () => {
    const card = await cardFor(makeBooking({ status: 'confirmed' }))

    expect(within(card).getByRole('button', { name: 'Cancel' })).toBeInTheDocument()
  })

  test('does not appear on a cancelled booking', async () => {
    const card = await cardFor(makeBooking({ status: 'cancelled' }))

    expect(within(card).queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument()
  })

  test('does not appear once the event has started', async () => {
    const booking = makeBooking({ status: 'confirmed' })

    const card = await cardFor(booking, new Date(booking.event.starts_at))

    expect(within(card).queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument()
  })
})
