import { useState } from 'react'
import type { Event } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../auth/useAuth'
import { Button } from '../../components/Button'
import { Loading } from '../../components/Loading'
import { Notice } from '../../components/Notice'
import { EmptyState, ErrorState } from '../../components/States'
import { EMPTY_EVENT_FORM, eventToForm, type EventPayload } from '../../lib/eventForm'
import { AdminEventRow, type AdminAction } from './AdminEventRow'
import { EventFormDialog } from './EventFormDialog'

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
    </div>
  )
}
