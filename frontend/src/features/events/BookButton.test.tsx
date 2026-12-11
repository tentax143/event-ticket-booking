import { screen, within } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { Event } from '../../api/types'
import { makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

async function bookButtonFor(event: Event, now?: Date) {
  server.use(http.get('/api/events', () => HttpResponse.json([event])))
  renderLoggedIn('/', { now })
  const card = await screen.findByRole('article', { name: event.name })
  return within(card).getByRole('button', { name: 'Book' })
}

describe('UI-04: the Book button', () => {
  test('is enabled for an event with seats that has not started', async () => {
    expect(await bookButtonFor(makeEvent({ seats_available: 5 }))).toBeEnabled()
  })

  test('is disabled for a sold-out event', async () => {
    expect(await bookButtonFor(makeEvent({ seats_available: 0 }))).toBeDisabled()
  })

  test('is disabled once the event has started, even if the list still shows it', async () => {
    const event = makeEvent({ starts_at: '2027-03-10T14:00:00Z' })

    expect(await bookButtonFor(event, new Date('2027-03-10T14:00:00Z'))).toBeDisabled()
  })
})
