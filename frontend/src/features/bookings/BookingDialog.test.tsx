import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function openDialog() {
  server.use(
    http.get('/api/events', () => HttpResponse.json([makeEvent({ id: 42, seats_available: 5 })])),
  )
  const user = userEvent.setup()
  renderLoggedIn('/')
  const card = await screen.findByRole('article', { name: 'Rock Night' })
  await user.click(within(card).getByRole('button', { name: 'Book' }))
  const dialog = screen.getByRole('dialog', { name: 'Book Rock Night' })
  return { user, dialog, tickets: within(dialog).getByLabelText('Tickets') }
}

describe('UI-05: the booking dialog', () => {
  test('opens for the event with one ticket and its total', async () => {
    const { dialog, tickets } = await openDialog()

    expect(tickets).toHaveValue(1)
    expect(within(dialog).getByText('₹1,500.00')).toBeInTheDocument()
    expect(within(dialog).getByRole('button', { name: 'Confirm booking' })).toBeEnabled()
  })

  test('shows a live total as the ticket count changes', async () => {
    const { user, dialog, tickets } = await openDialog()

    await user.clear(tickets)
    await user.type(tickets, '3')

    expect(within(dialog).getByText('₹4,500.00')).toBeInTheDocument()
  })

  test.each(['0', '6', '2.5'])(
    'refuses %s tickets: only whole numbers from 1 to the seats left',
    async (count) => {
      const { user, dialog, tickets } = await openDialog()

      await user.clear(tickets)
      await user.type(tickets, count)

      expect(tickets).toHaveAccessibleDescription('Choose a whole number from 1 to 5.')
      expect(within(dialog).getByRole('button', { name: 'Confirm booking' })).toBeDisabled()
    },
  )

  test('accepts every seat that is left', async () => {
    const { user, dialog, tickets } = await openDialog()

    await user.clear(tickets)
    await user.type(tickets, '5')

    expect(tickets).not.toHaveAccessibleDescription()
    expect(within(dialog).getByRole('button', { name: 'Confirm booking' })).toBeEnabled()
  })

  test('closes on Cancel without booking', async () => {
    const { user, dialog } = await openDialog()

    await user.click(within(dialog).getByRole('button', { name: 'Cancel' }))

    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  })

  test('books the tickets, closes, confirms and updates the seats left', async () => {
    let sent: unknown = null
    server.use(
      http.post('/api/events/:id/book', async ({ request, params }) => {
        sent = { id: params.id, body: await request.json() }
        return HttpResponse.json({ id: 9, event_id: 42, tickets: 3 }, { status: 201 })
      }),
    )
    const { user, tickets } = await openDialog()
    await user.clear(tickets)
    await user.type(tickets, '3')
    await user.click(screen.getByRole('button', { name: 'Confirm booking' }))

    expect(await screen.findByText('Booked 3 tickets for Rock Night.')).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    const card = screen.getByRole('article', { name: 'Rock Night' })
    expect(within(card).getByText('2 seats left')).toBeInTheDocument()
    expect(sent).toEqual({ id: '42', body: { tickets: 3 } })
  })

  test('shows a refusal from the API in the dialog and keeps it open', async () => {
    server.use(
      http.post('/api/events/:id/book', () =>
        HttpResponse.json(
          { code: 'INSUFFICIENT_SEATS', detail: 'Only 2 seats are left.' },
          { status: 409 },
        ),
      ),
    )
    const { user, dialog } = await openDialog()

    await user.click(within(dialog).getByRole('button', { name: 'Confirm booking' }))

    expect(await within(dialog).findByRole('alert')).toHaveTextContent('Only 2 seats are left.')
    expect(screen.getByRole('dialog', { name: 'Book Rock Night' })).toBeInTheDocument()
  })
})
