import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { Event } from '../../api/types'
import { admin, makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function openAdmin(events: Event[] = []) {
  server.use(http.get('/api/events', () => HttpResponse.json(events)))
  const user = userEvent.setup()
  renderLoggedIn('/admin', { user: admin })
  await screen.findByRole('heading', { name: 'Manage events' })
  return user
}

async function fillNewEvent(user: ReturnType<typeof userEvent.setup>) {
  await user.click(await screen.findByRole('button', { name: 'New event' }))
  const dialog = screen.getByRole('dialog', { name: 'New event' })
  const form = within(dialog)
  await user.type(form.getByLabelText('Code'), 'rock-1')
  await user.type(form.getByLabelText('Name'), 'Rock Night')
  await user.type(form.getByLabelText('Venue'), 'Hard Rock Cafe')
  await user.selectOptions(form.getByLabelText('Category'), 'Concert')
  await user.type(form.getByLabelText('Starts at'), '2027-03-10T19:30')
  await user.type(form.getByLabelText('Price (₹)'), '1500')
  await user.type(form.getByLabelText('Seats'), '100')
  return dialog
}

describe('UI-07: admins manage events', () => {
  test('lists the upcoming events with their admin actions', async () => {
    await openAdmin([makeEvent({ name: 'Rock Night' })])

    const row = await screen.findByRole('article', { name: 'Rock Night' })
    for (const action of ['Edit', 'Add seats', 'Delete']) {
      expect(within(row).getByRole('button', { name: action })).toBeInTheDocument()
    }
  })

  test('creates an event from the form and lists it', async () => {
    let sent: unknown = null
    server.use(
      http.post('/api/events', async ({ request }) => {
        sent = await request.json()
        return HttpResponse.json(makeEvent({ name: 'Rock Night' }), { status: 201 })
      }),
    )
    const user = await openAdmin()

    const dialog = await fillNewEvent(user)
    await user.click(within(dialog).getByRole('button', { name: 'Create event' }))

    expect(await screen.findByRole('article', { name: 'Rock Night' })).toBeInTheDocument()
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
    expect(sent).toEqual({
      code: 'ROCK-1',
      name: 'Rock Night',
      venue: 'Hard Rock Cafe',
      category: 'concert',
      starts_at: '2027-03-10T14:00:00.000Z',
      ticket_price_paise: 150000,
      seats_available: 100,
    })
  })

  test('shows the rules it breaks next to each field and sends nothing', async () => {
    let posts = 0
    server.use(
      http.post('/api/events', () => {
        posts += 1
        return HttpResponse.json({}, { status: 201 })
      }),
    )
    const user = await openAdmin()

    await user.click(await screen.findByRole('button', { name: 'New event' }))
    const dialog = screen.getByRole('dialog', { name: 'New event' })
    await user.click(within(dialog).getByRole('button', { name: 'Create event' }))

    expect(within(dialog).getByLabelText('Name')).toHaveAccessibleDescription(
      'Enter a name of at most 200 characters.',
    )
    expect(within(dialog).getByLabelText('Starts at')).toHaveAccessibleDescription(
      'Choose a date and time.',
    )
    expect(posts).toBe(0)
  })

  test('shows EVENT_CODE_TAKEN at the code field and API field errors at theirs', async () => {
    server.use(
      http.post('/api/events', () =>
        HttpResponse.json(
          { code: 'EVENT_CODE_TAKEN', detail: 'Another event already uses this code.' },
          { status: 409 },
        ),
      ),
    )
    const user = await openAdmin()

    const dialog = await fillNewEvent(user)
    await user.click(within(dialog).getByRole('button', { name: 'Create event' }))

    expect(await within(dialog).findByLabelText('Code')).toHaveAccessibleDescription(
      'Another event already uses this code.',
    )

    server.use(
      http.post('/api/events', () =>
        HttpResponse.json(
          {
            code: 'VALIDATION_ERROR',
            detail: 'starts_at: Must be after the current time.',
            errors: [{ field: 'starts_at', message: 'Must be after the current time.' }],
          },
          { status: 400 },
        ),
      ),
    )
    await user.click(within(dialog).getByRole('button', { name: 'Create event' }))

    expect(await within(dialog).findByText('Must be after the current time.')).toBeInTheDocument()
    expect(within(dialog).getByLabelText('Starts at')).toHaveAccessibleDescription(
      'Must be after the current time.',
    )
  })
})
