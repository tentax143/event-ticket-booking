import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function openDialog() {
  server.use(http.get('/api/events', () => HttpResponse.json([makeEvent({ seats_available: 5 })])))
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
})
