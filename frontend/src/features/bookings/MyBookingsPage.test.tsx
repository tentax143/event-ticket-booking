import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { Booking } from '../../api/types'
import { makeBooking } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

function myBookingsAre(bookings: Booking[]) {
  server.use(http.get('/api/bookings/me', () => HttpResponse.json(bookings)))
}

describe('UI-06: My Bookings', () => {
  test('lists each booking with its event, tickets, total and status', async () => {
    const confirmed = makeBooking()
    const cancelled = makeBooking({
      status: 'cancelled',
      tickets: 1,
      total_price_paise: 80000,
      cancelled_at: '2027-01-01T11:00:00Z',
      event: { ...makeBooking().event, name: 'Tech Summit' },
    })
    myBookingsAre([confirmed, cancelled])

    renderLoggedIn('/bookings')

    const first = await screen.findByRole('article', { name: 'Rock Night' })
    expect(within(first).getByText('Wed, 10 Mar 2027, 7:30 pm')).toBeInTheDocument()
    expect(within(first).getByText('3 tickets')).toBeInTheDocument()
    expect(within(first).getByText('₹4,500.00')).toBeInTheDocument()
    expect(within(first).getByText('Confirmed')).toBeInTheDocument()
    const second = screen.getByRole('article', { name: 'Tech Summit' })
    expect(within(second).getByText('1 ticket')).toBeInTheDocument()
    expect(within(second).getByText('₹800.00')).toBeInTheDocument()
    expect(within(second).getByText('Cancelled')).toBeInTheDocument()
  })

  test('is linked from the header', async () => {
    myBookingsAre([])

    renderLoggedIn('/bookings')

    expect(await screen.findByRole('link', { name: 'My bookings' })).toHaveAttribute(
      'href',
      '/bookings',
    )
  })

  test('says so when there are no bookings', async () => {
    myBookingsAre([])

    renderLoggedIn('/bookings')

    expect(await screen.findByText('You have no bookings yet.')).toBeInTheDocument()
  })

  test('shows a loading error with a way to try again', async () => {
    server.use(http.get('/api/bookings/me', () => HttpResponse.error()))

    renderLoggedIn('/bookings')

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server.')
    expect(screen.getByRole('button', { name: 'Try again' })).toBeInTheDocument()
  })
})
