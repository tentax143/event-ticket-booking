import type { ReactNode } from 'react'

/** A success message, announced politely, that the user can dismiss. */
export function Notice({ children, onDismiss }: { children: ReactNode; onDismiss: () => void }) {
  return (
    <div
      role="status"
      className="flex items-start justify-between gap-3 rounded-lg border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-800"
    >
      <span>{children}</span>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss"
        className="text-green-700 hover:text-green-900"
      >
        ×
      </button>
    </div>
  )
}
