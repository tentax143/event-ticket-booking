import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { admin, makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

test('UI-07: edits an event from a prefilled form, without seats', async () => {
  const event = makeEvent({ id: 7, code: 'ROCK-1', ticket_price_paise: 150050 })
  let sent: unknown = null
  server.use(
    http.get('/api/events', () => HttpResponse.json([event])),
    http.put('/api/events/7', async ({ request }) => {
      sent = await request.json()
      return HttpResponse.json({ ...event, name: 'Rock Night Live' })
    }),
  )
  const user = userEvent.setup()
  renderLoggedIn('/admin', { user: admin })
  const row = await screen.findByRole('article', { name: 'Rock Night' })

  await user.click(within(row).getByRole('button', { name: 'Edit' }))
  const form = within(screen.getByRole('dialog', { name: 'Edit Rock Night' }))
  expect(form.getByLabelText('Code')).toHaveValue('ROCK-1')
  expect(form.getByLabelText('Category')).toHaveValue('concert')
  expect(form.getByLabelText('Starts at')).toHaveValue('2027-03-10T19:30')
  expect(form.getByLabelText('Price (₹)')).toHaveValue(1500.5)
  expect(form.queryByLabelText('Seats')).not.toBeInTheDocument()

  await user.clear(form.getByLabelText('Name'))
  await user.type(form.getByLabelText('Name'), 'Rock Night Live')
  await user.click(form.getByRole('button', { name: 'Save changes' }))

  expect(await screen.findByRole('article', { name: 'Rock Night Live' })).toBeInTheDocument()
  expect(screen.queryByRole('dialog')).not.toBeInTheDocument()
  expect(sent).toEqual({
    code: 'ROCK-1',
    name: 'Rock Night Live',
    venue: 'Hard Rock Cafe, Pune',
    category: 'concert',
    starts_at: '2027-03-10T14:00:00.000Z',
    ticket_price_paise: 150050,
  })
})
