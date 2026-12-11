import { useState, type FormEvent } from 'react'
import { messageOf } from '../../api/errors'
import type { Booking, Event } from '../../api/types'
import { useAuth } from '../../auth/useAuth'
import { Alert } from '../../components/Alert'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { TextField } from '../../components/TextField'
import { formatDateTime, formatMoney } from '../../lib/format'
import { parseTickets } from '../../lib/rules'

/** UI-05: choose how many tickets to book, with the total shown as the count changes. */
export function BookingDialog({
  event,
  onClose,
  onBooked,
}: {
  event: Event
  onClose: () => void
  onBooked: (booking: Booking) => void
}) {
  const { api } = useAuth()
  const [text, setText] = useState('1')
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const tickets = parseTickets(text, event.seats_available)

  async function submit(formEvent: FormEvent<HTMLFormElement>) {
    formEvent.preventDefault()
    if (tickets === null) return
    setError(null)
    setSubmitting(true)
    try {
      onBooked(await api.request<Booking>('POST', `/api/events/${event.id}/book`, { tickets }))
    } catch (caught) {
      // UI-04: the list can be stale (sold out or started since), so the API's refusal is shown.
      setError(messageOf(caught))
      setSubmitting(false)
    }
  }

  return (
    <Dialog title={`Book ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert>{error}</Alert>}
        <p className="text-sm text-slate-600">
          {formatDateTime(event.starts_at)} · {event.venue}
        </p>
        <TextField
          label="Tickets"
          type="number"
          inputMode="numeric"
          min={1}
          max={event.seats_available}
          step={1}
          value={text}
          onChange={(change) => setText(change.target.value)}
          error={
            tickets === null
              ? `Choose a whole number from 1 to ${event.seats_available}.`
              : undefined
          }
          autoFocus
        />
        <p className="flex items-baseline justify-between text-slate-700">
          <span>
            Total ({formatMoney(event.ticket_price_paise)} × {tickets ?? '–'})
          </span>
          <strong className="text-lg text-slate-900">
            {tickets === null ? '–' : formatMoney(event.ticket_price_paise * tickets)}
          </strong>
        </p>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={tickets === null || submitting}>
            Confirm booking
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
