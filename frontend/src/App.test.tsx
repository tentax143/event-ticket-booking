import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import App from './App'

// Smoke test for the test setup itself (jsdom, Testing Library, jest-dom matchers).
test('renders the app name', () => {
  render(<App />)
  expect(screen.getByRole('heading', { name: 'Event Ticket Booking' })).toBeInTheDocument()
})
