import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { http, HttpResponse } from 'msw'
import { expect, test } from 'vitest'
import { alice } from '../test/fixtures'
import { renderApp, storedToken } from '../test/render'
import { server } from '../test/server'

test('logging out forgets the token and shows the login page', async () => {
  server.use(http.get('/api/auth/me', () => HttpResponse.json(alice)))
  renderApp('/', { token: 'token-1' })

  await userEvent.setup().click(await screen.findByRole('button', { name: 'Log out' }))

  expect(await screen.findByRole('heading', { name: 'Log in' })).toBeInTheDocument()
  expect(storedToken()).toBeNull()
})
