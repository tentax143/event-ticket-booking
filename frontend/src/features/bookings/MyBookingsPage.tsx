import { useState } from 'react'
import type { Booking } from '../../api/types'
import { useFetch } from '../../api/useFetch'
import { useAuth } from '../../auth/useAuth'
import { ConfirmDialog } from '../../components/ConfirmDialog'
import { Loading } from '../../components/Loading'
import { Notice } from '../../components/Notice'
import { EmptyState, ErrorState } from '../../components/States'
import { BookingCard } from './BookingCard'

export default function MyBookingsPage() {
  const { api } = useAuth()
  const { state, reload } = useFetch<Booking[]>('/api/bookings/me')
  const [cancelling, setCancelling] = useState<Booking | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  async function cancel(booking: Booking) {
    await api.request<Booking>('POST', `/api/bookings/${booking.id}/cancel`)
    setCancelling(null)
    setNotice('Booking cancelled.')
    reload()
  }

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-semibold text-slate-900">My bookings</h1>
      {notice && <Notice onDismiss={() => setNotice(null)}>{notice}</Notice>}
      {state.status === 'loading' && <Loading label="Loading your bookings…" />}
      {state.status === 'error' && <ErrorState message={state.message} onRetry={reload} />}
      {state.status === 'ready' &&
        (state.data.length === 0 ? (
          <EmptyState>You have no bookings yet.</EmptyState>
        ) : (
          <div className="space-y-3">
            {state.data.map((booking) => (
              <BookingCard key={booking.id} booking={booking} onCancel={setCancelling} />
            ))}
          </div>
        ))}
      {cancelling && (
        <ConfirmDialog
          title="Cancel this booking?"
          confirmLabel="Cancel booking"
          cancelLabel="Keep booking"
          onConfirm={() => cancel(cancelling)}
          onClose={() => setCancelling(null)}
        >
          Your {cancelling.tickets} {cancelling.tickets === 1 ? 'ticket' : 'tickets'} for{' '}
          {cancelling.event.name} will be released.
        </ConfirmDialog>
      )}
    </div>
  )
}
