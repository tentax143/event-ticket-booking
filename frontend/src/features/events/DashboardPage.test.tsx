import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

describe('UI-02: the dashboard lists upcoming events', () => {
  test('shows each event with venue, category, local time, price and seats left', async () => {
    server.use(http.get('/api/events', () => HttpResponse.json([makeEvent()])))

    renderLoggedIn('/')

    const card = await screen.findByRole('article', { name: 'Rock Night' })
    expect(within(card).getByText('Hard Rock Cafe, Pune')).toBeInTheDocument()
    expect(within(card).getByText('Concert')).toBeInTheDocument()
    expect(within(card).getByText('Wed, 10 Mar 2027, 7:30 pm')).toBeInTheDocument()
    expect(within(card).getByText('₹1,500.00')).toBeInTheDocument()
    expect(within(card).getByText('5 seats left')).toBeInTheDocument()
  })

  test('marks a sold-out event instead of showing seats left', async () => {
    server.use(
      http.get('/api/events', () =>
        HttpResponse.json([makeEvent({ name: 'Full House', seats_available: 0 })]),
      ),
    )

    renderLoggedIn('/')

    const card = await screen.findByRole('article', { name: 'Full House' })
    expect(within(card).getByText('Sold out')).toBeInTheDocument()
    expect(within(card).queryByText(/seats? left/)).not.toBeInTheDocument()
  })
})

describe('UI-09: loading, empty and error states', () => {
  test('shows a loading state while the events load', async () => {
    server.use(http.get('/api/events', () => delay('infinite')))

    renderLoggedIn('/')

    // The session check shows its own status first, so look for this page's one by its text.
    expect(await screen.findByText('Loading events…')).toBeInTheDocument()
  })

  test('says so when there are no upcoming events', async () => {
    server.use(http.get('/api/events', () => HttpResponse.json([])))

    renderLoggedIn('/')

    expect(await screen.findByText('No upcoming events.')).toBeInTheDocument()
  })

  test('shows the error and loads again on "Try again"', async () => {
    let calls = 0
    server.use(
      http.get('/api/events', () => {
        calls += 1
        return calls === 1 ? HttpResponse.error() : HttpResponse.json([makeEvent()])
      }),
    )
    renderLoggedIn('/')

    expect(await screen.findByRole('alert')).toHaveTextContent('Could not reach the server.')
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }))

    expect(await screen.findByRole('article', { name: 'Rock Night' })).toBeInTheDocument()
  })
})
