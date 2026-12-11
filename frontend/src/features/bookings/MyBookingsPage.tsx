import type { Booking } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { Loading } from '../../components/Loading'
import { EmptyState, ErrorState } from '../../components/States'
import { BookingCard } from './BookingCard'

export default function MyBookingsPage() {
  const { state, reload } = useFetch<Booking[]>('/api/bookings/me')

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">My bookings</h1>
      {state.status === 'loading' && <Loading label="Loading your bookings…" />}
      {state.status === 'error' && <ErrorState message={state.message} onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data.length === 0 ? (
          <EmptyState>You have no bookings yet.</EmptyState>
        ) : (
          <div className="space-y-3">
            {state.data.map((booking) => (
              <BookingCard key={booking.id} booking={booking} />
            ))}
          </div>
        ))}
    </div>
  )
}
