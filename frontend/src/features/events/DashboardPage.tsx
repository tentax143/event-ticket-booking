import type { Event } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { Loading } from '../../components/Loading'
import { EmptyState, ErrorState } from '../../components/States'
import { EventCard } from './EventCard'

export default function DashboardPage() {
  const { state, reload } = useFetch<Event[]>('/api/events')

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Upcoming events</h1>
      {state.status === 'loading' && <Loading label="Loading events…" />}
      {state.status === 'error' && <ErrorState message={state.message} onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data.length === 0 ? (
          <EmptyState>No upcoming events.</EmptyState>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {state.data.map((event) => (
              <EventCard key={event.id} event={event} />
            ))}
          </div>
        ))}
    </div>
  )
}
