import { useId } from 'react'
import type { Event } from '../../api/types'
import { Button } from '../../components/Button'
import { categoryLabel, formatDateTime, formatMoney } from '../../lib/format'

export type AdminAction = 'edit' | 'seats' | 'delete'

/** UI-07: one event in the admin list, with its actions. */
export function AdminEventRow({
  event,
  onAction,
}: {
  event: Event
  onAction: (action: AdminAction, event: Event) => void
}) {
  const titleId = useId()
  return (
    <article
      aria-labelledby={titleId}
      className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm md:flex-row md:items-center md:justify-between"
    >
      <div className="space-y-1">
        <h2 id={titleId} className="font-semibold text-slate-900">
          {event.name}
        </h2>
        <p className="text-sm text-slate-600">
          {event.code} · {categoryLabel(event.category)} · {formatDateTime(event.starts_at)}
        </p>
        <p className="text-sm text-slate-600">
          {event.venue} · {formatMoney(event.ticket_price_paise)} · {event.seats_available} seats
          left
        </p>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button variant="secondary" onClick={() => onAction('edit', event)}>
          Edit
        </Button>
        <Button variant="secondary" onClick={() => onAction('seats', event)}>
          Add seats
        </Button>
        <Button variant="danger" onClick={() => onAction('delete', event)}>
          Delete
        </Button>
      </div>
    </article>
  )
}
