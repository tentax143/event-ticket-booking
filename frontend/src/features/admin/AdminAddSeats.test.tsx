import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { admin, makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

const event = makeEvent({ id: 7, seats_available: 5 })

async function openAddSeats() {
  server.use(http.get('/api/events', () => HttpResponse.json([event])))
  const user = userEvent.setup()
  renderLoggedIn('/admin', { user: admin })
  const row = await screen.findByRole('article', { name: 'Rock Night' })
  await user.click(within(row).getByRole('button', { name: 'Add seats' }))
  const dialog = screen.getByRole('dialog', { name: 'Add seats to Rock Night' })
  return { user, dialog, seats: within(dialog).getByLabelText('Seats to add') }
}

describe('UI-07: adding seats', () => {
  test('adds the seats and shows the new count', async () => {
    let sent: unknown = null
    server.use(
      http.post('/api/events/7/add-seats', async ({ request }) => {
        sent = await request.json()
        return HttpResponse.json({ ...event, seats_available: 15 })
      }),
    )
    const { user, dialog, seats } = await openAddSeats()

    await user.type(seats, '10')
    await user.click(within(dialog).getByRole('button', { name: 'Add seats' }))

    expect(await screen.findByText('Added 10 seats to Rock Night.')).toBeInTheDocument()
    expect(screen.getByRole('article', { name: 'Rock Night' })).toHaveTextContent('15 seats left')
    expect(sent).toEqual({ seats: 10 })
  })

  test.each(['0', '100001', '2.5'])('refuses %s seats', async (count) => {
    const { user, dialog, seats } = await openAddSeats()

    await user.type(seats, count)

    expect(seats).toHaveAccessibleDescription('Choose a whole number from 1 to 1,00,000.')
    expect(within(dialog).getByRole('button', { name: 'Add seats' })).toBeDisabled()
  })
})
