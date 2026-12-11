import { useState } from 'react'
import type { Event } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { Loading } from '../../components/Loading'
import { EmptyState, ErrorState } from '../../components/States'
import { BookingDialog } from '../bookings/BookingDialog'
import { searchQuery } from '../../lib/search'
import { EventCard } from './EventCard'
import { SearchForm } from './SearchForm'

export default function DashboardPage() {
  const [query, setQuery] = useState('')
  const [booking, setBooking] = useState<Event | null>(null)
  const { state, reload } = useFetch<Event[]>(query ? `/api/events/search?${query}` : '/api/events')

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Upcoming events</h1>
      <SearchForm
        onSearch={(filters) => setQuery(searchQuery(filters))}
        onClear={() => setQuery('')}
      />
      {state.status === 'loading' && <Loading label="Loading events…" />}
      {state.status === 'error' && <ErrorState message={state.message} onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data.length === 0 ? (
          <EmptyState>
            {query ? 'No events match these filters.' : 'No upcoming events.'}
          </EmptyState>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {state.data.map((event) => (
              <EventCard key={event.id} event={event} onBook={setBooking} />
            ))}
          </div>
        ))}
      {booking && <BookingDialog event={booking} onClose={() => setBooking(null)} />}
    </div>
  )
}
