import { useState } from 'react'
import type { Booking, Event } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { Loading } from '../../components/Loading'
import { Notice } from '../../components/Notice'
import { EmptyState, ErrorState } from '../../components/States'
import { BookingDialog } from '../bookings/BookingDialog'
import { searchQuery } from '../../lib/search'
import { EventCard } from './EventCard'
import { SearchForm } from './SearchForm'

export default function DashboardPage() {
  const [query, setQuery] = useState('')
  const [booking, setBooking] = useState<Event | null>(null)
  const [notice, setNotice] = useState<string | null>(null)
  const { state, reload, update } = useFetch<Event[]>(
    query ? `/api/events/search?${query}` : '/api/events',
  )

  function booked({ event_id, tickets }: Booking) {
    setBooking(null)
    update((events) =>
      events.map((event) =>
        event.id === event_id
          ? { ...event, seats_available: event.seats_available - tickets }
          : event,
      ),
    )
    setNotice(`Booked ${tickets} ${tickets === 1 ? 'ticket' : 'tickets'} for ${booking?.name}.`)
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">Upcoming events</h1>
      {notice && <Notice onDismiss={() => setNotice(null)}>{notice}</Notice>}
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
      {booking && (
        <BookingDialog event={booking} onClose={() => setBooking(null)} onBooked={booked} />
      )}
    </div>
  )
}
