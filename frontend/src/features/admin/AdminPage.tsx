import { useState } from 'react'
import { ApiError } from '../../api/client'
import type { Event } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../auth/useAuth'
import { Button } from '../../components/Button'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { Loading } from '../../components/Loading'
import { Notice } from '../../components/Notice'
import { EmptyState, ErrorState } from '../../components/States'
import { EMPTY_EVENT_FORM, eventToForm, type EventPayload } from '../../lib/eventForm'
import { AddSeatsDialog } from './AddSeatsDialog'
import { AdminEventRow, type AdminAction } from './AdminEventRow'
import { EventFormDialog } from './EventFormDialog'

/** DEL-02: an event with bookings is never deleted, so asking again cannot help. */
function hasBookings(error: unknown): error is ApiError {
  return error instanceof ApiError && error.code === 'EVENT_HAS_BOOKINGS'
}

/** The list order of the API (LIST-03): soonest first, then by id. */
function byStart(a: Event, b: Event): number {
  return a.starts_at.localeCompare(b.starts_at) || a.id - b.id
}

export default function AdminPage() {
  const { api } = useAuth()
  const { state, reload, update } = useFetch<Event[]>('/api/events')
  const [creating, setCreating] = useState(false)
  const [action, setAction] = useState<{ kind: AdminAction; event: Event } | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  function created(event: Event) {
    setCreating(false)
    update((events) => [...events, event].sort(byStart))
    setNotice(`Created ${event.name}.`)
  }

  function saved(event: Event) {
    setAction(null)
    update((events) => events.map((each) => (each.id === event.id ? event : each)).sort(byStart))
    setNotice(`Saved ${event.name}.`)
  }

  function seatsAdded(event: Event, seats: number) {
    setAction(null)
    update((events) => events.map((each) => (each.id === event.id ? event : each)))
    setNotice(`Added ${seats} ${seats === 1 ? 'seat' : 'seats'} to ${event.name}.`)
  }

  async function remove(event: Event) {
    try {
      await api.request<void>('DELETE', `/api/events/${event.id}`)
    } catch (caught) {
      if (hasBookings(caught)) {
        throw new ApiError(
          caught.status,
          caught.code,
          `${event.name} has bookings, so it cannot be deleted: bookings, even cancelled ones, keep their event.`,
        )
      }
      throw caught
    }
    setAction(null)
    update((events) => events.filter((each) => each.id !== event.id))
    setNotice(`Deleted ${event.name}.`)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold text-slate-900">Manage events</h1>
        <Button onClick={() => setCreating(true)}>New event</Button>
      </div>
      {notice && <Notice onDismiss={() => setNotice(null)}>{notice}</Notice>}
      {state.status === 'loading' && <Loading label="Loading events…" />}
      {state.status === 'error' && <ErrorState message={state.message} onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data.length === 0 ? (
          <EmptyState>No upcoming events. Create one with “New event”.</EmptyState>
        ) : (
          <div className="space-y-3">
            {state.data.map((event) => (
              <AdminEventRow
                key={event.id}
                event={event}
                onAction={(kind, target) => setAction({ kind, event: target })}
              />
            ))}
          </div>
        ))}
      {creating && (
        <EventFormDialog
          title="New event"
          submitLabel="Create event"
          initial={EMPTY_EVENT_FORM}
          withSeats
          save={(payload: EventPayload) => api.request<Event>('POST', '/api/events', payload)}
          onSaved={created}
          onClose={() => setCreating(false)}
        />
      )}
      {action?.kind === 'edit' && (
        <EventFormDialog
          title={`Edit ${action.event.name}`}
          submitLabel="Save changes"
          initial={eventToForm(action.event)}
          withSeats={false}
          save={(payload) => api.request<Event>('PUT', `/api/events/${action.event.id}`, payload)}
          onSaved={saved}
          onClose={() => setAction(null)}
        />
      )}
      {action?.kind === 'seats' && (
        <AddSeatsDialog event={action.event} onAdded={seatsAdded} onClose={() => setAction(null)} />
      )}
      {action?.kind === 'delete' && (
        <ConfirmDialog
          title={`Delete ${action.event.name}?`}
          confirmLabel="Delete event"
          cancelLabel="Keep event"
          onConfirm={() => remove(action.event)}
          onClose={() => setAction(null)}
          isFinal={hasBookings}
        >
          This cannot be undone.
        </ConfirmDialog>
      )}
    </div>
  )
}
