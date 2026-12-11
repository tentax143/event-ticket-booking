import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { admin, makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function deleteRockNight() {
  server.use(http.get('/api/events', () => HttpResponse.json([makeEvent({ id: 7 })])))
  const user = userEvent.setup()
  renderLoggedIn('/admin', { user: admin })
  const row = await screen.findByRole('article', { name: 'Rock Night' })
  await user.click(within(row).getByRole('button', { name: 'Delete' }))
  const dialog = screen.getByRole('dialog', { name: 'Delete Rock Night?' })
  await user.click(within(dialog).getByRole('button', { name: 'Delete event' }))
  return dialog
}

describe('UI-07: deleting an event', () => {
  test('asks first, then deletes it and takes it off the list', async () => {
    let deleted = false
    server.use(
      http.delete('/api/events/7', () => {
        deleted = true
        return new HttpResponse(null, { status: 204 })
      }),
    )

    await deleteRockNight()

    expect(await screen.findByText('Deleted Rock Night.')).toBeInTheDocument()
    expect(screen.queryByRole('article', { name: 'Rock Night' })).not.toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(deleted).toBe(true)
  })

  test('explains EVENT_HAS_BOOKINGS instead of deleting', async () => {
    server.use(
      http.delete('/api/events/7', () =>
        HttpResponse.json(
          { code: 'EVENT_HAS_BOOKINGS', detail: 'The event has bookings.' },
          { status: 409 },
        ),
      ),
    )

    const dialog = await deleteRockNight()

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      'Rock Night has bookings, so it cannot be deleted: bookings, even cancelled ones, keep their event.',
    )
    expect(screen.getByRole('article', { name: 'Rock Night' })).toBeInTheDocument()
  })
})
