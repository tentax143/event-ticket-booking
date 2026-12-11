import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { delay, http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import { makeEvent } from '../../test/fixtures'
import { renderLoggedIn } from '../../test/render'
import { server } from '../../test/server'

function searchesReturn(events: ReturnType<typeof makeEvent>[]) {
  const sent: Record<string, string>[] = []
  server.use(
    http.get('/api/events/search', ({ request }) => {
      sent.push(Object.fromEntries(new URL(request.url).searchParams))
      return HttpResponse.json(events)
    }),
  )
  return sent
}

describe('UI-03: search and filter', () => {
  test('sends only the filled-in filters and shows the matches', async () => {
    server.use(http.get('/api/events', () => HttpResponse.json([makeEvent()])))
    const sent = searchesReturn([makeEvent({ name: 'Rock Revival' })])
    const user = userEvent.setup()
    renderLoggedIn('/')
    await screen.findByRole('article', { name: 'Rock Night' })

    await user.type(screen.getByLabelText('Name'), 'rock')
    await user.selectOptions(screen.getByLabelText('Category'), 'Concert')
    await user.type(screen.getByLabelText('From'), '2027-03-10')
    await user.type(screen.getByLabelText('Max price (₹)'), '1500')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    expect(await screen.findByRole('article', { name: 'Rock Revival' })).toBeInTheDocument()
    expect(sent).toEqual([
      {
        name: 'rock',
        category: 'concert',
        date_from: '2027-03-09T18:30:00.000Z',
        price_max: '150000',
      },
    ])
  })

  test('says when nothing matches, and Clear goes back to every upcoming event', async () => {
    server.use(http.get('/api/events', () => HttpResponse.json([makeEvent()])))
    searchesReturn([])
    const user = userEvent.setup()
    renderLoggedIn('/')
    await screen.findByRole('article', { name: 'Rock Night' })

    await user.type(screen.getByLabelText('Venue'), 'nowhere')
    await user.click(screen.getByRole('button', { name: 'Search' }))
    expect(await screen.findByText('No events match these filters.')).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Clear' }))
    expect(await screen.findByRole('article', { name: 'Rock Night' })).toBeInTheDocument()
    expect(screen.getByLabelText('Venue')).toHaveValue('')
  })

  test('shows the loading state, not the previous results, while a search runs', async () => {
    server.use(
      http.get('/api/events', () => HttpResponse.json([makeEvent()])),
      http.get('/api/events/search', () => delay('infinite')),
    )
    const user = userEvent.setup()
    renderLoggedIn('/')
    await screen.findByRole('article', { name: 'Rock Night' })

    await user.type(screen.getByLabelText('Name'), 'jazz')
    await user.click(screen.getByRole('button', { name: 'Search' }))

    expect(await screen.findByText('Loading events…')).toBeInTheDocument()
    expect(screen.queryByRole('article', { name: 'Rock Night' })).not.toBeInTheDocument()
  })
})
