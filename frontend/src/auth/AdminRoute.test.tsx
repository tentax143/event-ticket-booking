import { screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { describe, expect, test } from 'vitest'
import type { User } from '../api/types'
import { admin, alice } from '../test/fixtures'
import { renderApp } from '../test/render'
import { server } from '../test/server'

function loggedInAs(user: User) {
  server.use(http.get('/api/auth/me', () => HttpResponse.json(user)))
}

describe('UI-07: admin pages are for admins only', () => {
  test('sends a normal user who opens /admin to the dashboard, with no Admin link', async () => {
    loggedInAs(alice)

    renderApp('/admin', { token: 'token-1' })

    expect(await screen.findByRole('heading', { name: 'Upcoming events' })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Manage events' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Admin' })).not.toBeInTheDocument()
  })

  test('lets an admin open /admin and shows them the Admin link', async () => {
    loggedInAs(admin)

    renderApp('/admin', { token: 'token-2' })

    expect(await screen.findByRole('heading', { name: 'Manage events' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Admin' })).toHaveAttribute('href', '/admin')
  })
})
