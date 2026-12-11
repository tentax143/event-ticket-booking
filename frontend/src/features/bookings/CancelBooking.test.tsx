import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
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

describe('UI-06: cancelling a booking', () => {
  test('asks for confirmation, and "Keep booking" sends nothing', async () => {
    let cancels = 0
    server.use(
      http.post('/api/bookings/:id/cancel', () => {
        cancels += 1
        return HttpResponse.json({})
      }),
    )
    const user = userEvent.setup()
    const card = await cardFor(makeBooking())

    await user.click(within(card).getByRole('button', { name: 'Cancel' }))
    const dialog = screen.getByRole('dialog', { name: 'Cancel this booking?' })
    expect(dialog).toHaveTextContent('Your 3 tickets for Rock Night will be released.')
    await user.click(within(dialog).getByRole('button', { name: 'Keep booking' }))

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(cancels).toBe(0)
  })

  test('cancels after confirmation and refreshes the list', async () => {
    const booking = makeBooking({ id: 77 })
    const cancelled = { ...booking, status: 'cancelled', cancelled_at: '2027-01-01T12:00:00Z' }
    let cancelledId: unknown = null
    server.use(
      http.get('/api/bookings/me', () => HttpResponse.json([cancelledId ? cancelled : booking])),
      http.post('/api/bookings/:id/cancel', ({ params }) => {
        cancelledId = params.id
        return HttpResponse.json(cancelled)
      }),
    )
    const user = userEvent.setup()
    renderLoggedIn('/bookings')
    const card = await screen.findByRole('article', { name: 'Rock Night' })

    await user.click(within(card).getByRole('button', { name: 'Cancel' }))
    await user.click(screen.getByRole('button', { name: 'Cancel booking' }))

    expect(await screen.findByText('Booking cancelled.')).toBeInTheDocument()
    const refreshed = await screen.findByRole('article', { name: 'Rock Night' })
    expect(within(refreshed).getByText('Cancelled')).toBeInTheDocument()
    expect(within(refreshed).queryByRole('button', { name: 'Cancel' })).not.toBeInTheDocument()
    expect(cancelledId).toBe('77')
  })

  test('shows a refusal from the API in the confirmation', async () => {
    server.use(
      http.post('/api/bookings/:id/cancel', () =>
        HttpResponse.json(
          { code: 'EVENT_ALREADY_STARTED', detail: 'The event has already started.' },
          { status: 409 },
        ),
      ),
    )
    const user = userEvent.setup()
    const card = await cardFor(makeBooking())

    await user.click(within(card).getByRole('button', { name: 'Cancel' }))
    await user.click(screen.getByRole('button', { name: 'Cancel booking' }))

    const dialog = screen.getByRole('dialog', { name: 'Cancel this booking?' })
    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'The event has already started.',
    )
  })
})
