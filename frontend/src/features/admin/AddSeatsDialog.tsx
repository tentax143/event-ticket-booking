import { useState, type FormEvent } from 'react'
import { messageOf } from '../../api/errors'
import type { Event } from '../../api/types'
import { useAuth } from '../../auth/useAuth'
import { Alert } from '../../components/Alert'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { TextField } from '../../components/TextField'
import { parseTickets } from '../../lib/rules'

// SEAT-02: the API takes 1 to MAX_SEATS seats at a time.
const MAX_SEATS = 100_000

/** UI-07: add seats to an event, e.g. when a bigger hall is booked. */
export function AddSeatsDialog({
  event,
  onAdded,
  onClose,
}: {
  event: Event
  onAdded: (event: Event, seats: number) => void
  onClose: () => void
}) {
  const { api } = useAuth()
  const [text, setText] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const seats = parseTickets(text, MAX_SEATS)

  async function submit(formEvent: FormEvent<HTMLFormElement>) {
    formEvent.preventDefault()
    if (seats === null) return
    setError(null)
    setSaving(true)
    try {
      onAdded(
        await api.request<Event>('POST', `/api/events/${event.id}/add-seats`, { seats }),
        seats,
      )
    } catch (caught) {
      setError(messageOf(caught))
      setSaving(false)
    }
  }

  return (
    <Dialog title={`Add seats to ${event.name}`} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert>{error}</Alert>}
        <p className="text-sm text-slate-600">{event.seats_available} seats left now.</p>
        <TextField
          label="Seats to add"
          type="number"
          inputMode="numeric"
          min={1}
          max={MAX_SEATS}
          step={1}
          value={text}
          onChange={(change) => setText(change.target.value)}
          error={text && seats === null ? 'Choose a whole number from 1 to 1,00,000.' : undefined}
          autoFocus
        />
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={seats === null || saving}>
            Add seats
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
