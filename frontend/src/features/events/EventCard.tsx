import { useId } from 'react'
import type { Event } from '../../api/types'
import { Button } from '../../components/Button'
import { useNow } from '../../lib/clock'
import { categoryLabel, formatDateTime, formatMoney } from '../../lib/format'
import { canBook } from '../../lib/rules'

function seatsLeft(seats: number): string {
  return `${seats} ${seats === 1 ? 'seat' : 'seats'} left`
}

/** UI-02: one upcoming event, with its seats left or a "Sold out" badge. */
export function EventCard({ event, onBook }: { event: Event; onBook: (event: Event) => void }) {
  const titleId = useId()
  const soldOut = event.seats_available === 0
  const now = useNow()
  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
    >
      <div className="flex items-start justify-between gap-2">
        <h2 id={titleId} className="text-lg font-semibold text-slate-900">
          {event.name}
        </h2>
        <span className="shrink-0 rounded-full bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-700">
          {categoryLabel(event.category)}
        </span>
      </div>
      <dl className="space-y-1 text-sm text-slate-600">
        <div>
          <dt className="sr-only">When</dt>
          <dd>{formatDateTime(event.starts_at)}</dd>
        </div>
        <div>
          <dt className="sr-only">Where</dt>
          <dd>{event.venue}</dd>
        </div>
      </dl>
      <div className="mt-auto flex items-center justify-between gap-2 pt-2">
        <span className="text-lg font-semibold text-slate-900">
          {formatMoney(event.ticket_price_paise)}
        </span>
        {soldOut ? (
          <span className="rounded-full bg-red-50 px-2 py-0.5 text-sm font-medium text-red-700">
            Sold out
          </span>
        ) : (
          <span className="text-sm text-slate-600">{seatsLeft(event.seats_available)}</span>
        )}
      </div>
      <Button disabled={!canBook(event, now)} onClick={() => onBook(event)}>
        Book
      </Button>
    </article>
  )
}
