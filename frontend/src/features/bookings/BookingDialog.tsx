import { useState, type FormEvent } from 'react'
import type { Event } from '../../api/types'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { TextField } from '../../components/TextField'
import { formatDateTime, formatMoney } from '../../lib/format'
import { parseTickets } from '../../lib/rules'

/** UI-05: choose how many tickets to book, with the total shown as the count changes. */
export function BookingDialog({ event, onClose }: { event: Event; onClose: () => void }) {
  const [text, setText] = useState('1')
  const tickets = parseTickets(text, event.seats_available)

  function submit(formEvent: FormEvent<HTMLFormElement>) {
    formEvent.preventDefault()
  }

  return (
    <Dialog title={`Book ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4" noValidate>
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
          <Button type="submit" disabled={tickets === null}>
            Confirm booking
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
