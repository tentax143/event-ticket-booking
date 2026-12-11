import { screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { renderApp } from '../test/render'

test('UI-09: an unknown path shows "Page not found" with a way back, not a blank page', async () => {
  renderApp('/no-such-page')

  expect(await screen.findByRole('heading', { name: 'Page not found' })).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Back to events' })).toHaveAttribute('href', '/')
})
