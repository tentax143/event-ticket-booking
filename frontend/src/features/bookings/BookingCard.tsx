import { useId } from 'react'
import type { Booking } from '../../api/types'
import { Button } from '../../components/Button'
import { useNow } from '../../lib/clock'
import { formatDateTime, formatMoney } from '../../lib/format'
import { canCancel } from '../../lib/rules'

const statusStyles = {
  confirmed: 'bg-green-50 text-green-700',
  cancelled: 'bg-slate-100 text-slate-600',
} as const

/** UI-06: one of the user's bookings: its event, tickets, total and status. */
export function BookingCard({
  booking,
  onCancel,
}: {
  booking: Booking
  onCancel: (booking: Booking) => void
}) {
  const titleId = useId()
  const now = useNow()
  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="space-y-1">
        <h2 id={titleId} className="text-lg font-semibold text-slate-900">
          {booking.event.name}
        </h2>
        <p className="text-sm text-slate-600">{formatDateTime(booking.event.starts_at)}</p>
        <p className="text-sm text-slate-600">{booking.event.venue}</p>
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 sm:justify-end">
        <span className="text-sm text-slate-700">
          {booking.tickets} {booking.tickets === 1 ? 'ticket' : 'tickets'}
        </span>
        <span className="font-semibold text-slate-900">
          {formatMoney(booking.total_price_paise)}
        </span>
        <span
          className={`rounded-full px-2 py-0.5 text-sm font-medium ${statusStyles[booking.status]}`}
        >
          {booking.status === 'confirmed' ? 'Confirmed' : 'Cancelled'}
        </span>
        {canCancel(booking, now) && (
          <Button variant="secondary" onClick={() => onCancel(booking)}>
            Cancel
          </Button>
        )}
      </div>
    </article>
  )
}
