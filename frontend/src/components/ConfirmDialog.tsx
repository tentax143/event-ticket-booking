import { useState, type ReactNode } from 'react'
import { messageOf } from '../api/errors'
import { Alert } from './Alert'
import { Button } from './Button'
import { Dialog } from './Dialog'

/**
 * Asks before a destructive action. `onConfirm` runs the action; if it throws, the error is shown
 * here and the dialog stays open, otherwise the caller closes it.
 *
 * An error for which `isFinal` is true means confirming again cannot succeed: the dialog then shows
 * only the explanation and a Close button. Any other error leaves the confirm button for a retry.
 */
export function ConfirmDialog({
  title,
  children,
  confirmLabel,
  cancelLabel,
  onConfirm,
  onClose,
  isFinal = () => false,
}: {
  title: string
  children: ReactNode
  confirmLabel: string
  cancelLabel: string
  onConfirm: () => Promise<void>
  onClose: () => void
  isFinal?: (error: unknown) => boolean
}) {
  const [error, setError] = useState<string | null>(null)
  const [final, setFinal] = useState(false)
  const [busy, setBusy] = useState(false)

  async function confirm() {
    setError(null)
    setBusy(true)
    try {
      await onConfirm()
    } catch (caught) {
      setError(messageOf(caught))
      setFinal(isFinal(caught))
      setBusy(false)
    }
  }

  return (
    <Dialog title={title} onClose={onClose}>
      <div className="space-y-4">
        {error && <Alert>{error}</Alert>}
        {!final && <div className="text-slate-700">{children}</div>}
        <div className="flex flex-wrap justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            {final ? 'Close' : cancelLabel}
          </Button>
          {!final && (
            <Button variant="danger" onClick={confirm} disabled={busy}>
              {confirmLabel}
            </Button>
          )}
        </div>
      </div>
    </Dialog>
  )
}
