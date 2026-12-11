import { useState, type FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { messageOf } from '../../api/errors'
import { CATEGORIES, type Event } from '../../api/types'
import { Alert } from '../../components/Alert'
import { Button } from '../../components/Button'
import { Dialog } from '../../components/Dialog'
import { SelectField } from '../../components/SelectField'
import { TextField } from '../../components/TextField'
import { useNow } from '../../lib/clock'
import {
  FORM_FIELD_OF,
  validateEvent,
  type EventFormErrors,
  type EventFormValues,
  type EventPayload,
} from '../../lib/eventForm'
import { categoryLabel } from '../../lib/format'

const categoryOptions = [
  { value: '', label: 'Choose…' },
  ...CATEGORIES.map((category) => ({ value: category, label: categoryLabel(category) })),
]

/** The API's refusal as errors on the form's own fields (UI-07). */
function formErrorsOf(error: unknown): EventFormErrors {
  if (!(error instanceof ApiError)) return {}
  if (error.code === 'EVENT_CODE_TAKEN') return { code: error.message }
  const errors: EventFormErrors = {}
  for (const { field, message } of error.fieldErrors) {
    const formField = FORM_FIELD_OF[field]
    if (formField) errors[formField] = message
  }
  return errors
}

/** UI-07: create or edit an event, with the API's rules checked before and after sending. */
export function EventFormDialog({
  title,
  submitLabel,
  initial,
  withSeats,
  save,
  onSaved,
  onClose,
}: {
  title: string
  submitLabel: string
  initial: EventFormValues
  withSeats: boolean
  save: (payload: EventPayload) => Promise<Event>
  onSaved: (event: Event) => void
  onClose: () => void
}) {
  const now = useNow()
  const [values, setValues] = useState(initial)
  const [errors, setErrors] = useState<EventFormErrors>({})
  const [error, setError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)

  function field(key: keyof EventFormValues) {
    return {
      value: values[key],
      error: errors[key],
      onChange: (event: { target: { value: string } }) =>
        setValues((current) => ({ ...current, [key]: event.target.value })),
    }
  }

  async function submit(formEvent: FormEvent<HTMLFormElement>) {
    formEvent.preventDefault()
    setError(null)
    const checked = validateEvent(values, now, { withSeats })
    setErrors(checked.errors)
    if (!checked.payload) return
    setSaving(true)
    try {
      onSaved(await save(checked.payload))
    } catch (caught) {
      const fromApi = formErrorsOf(caught)
      setErrors(fromApi)
      if (Object.keys(fromApi).length === 0) setError(messageOf(caught))
      setSaving(false)
    }
  }

  return (
    <Dialog title={title} onClose={onClose}>
      <form onSubmit={submit} className="space-y-4" noValidate>
        {error && <Alert>{error}</Alert>}
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Code" autoCapitalize="characters" {...field('code')} />
          <SelectField label="Category" options={categoryOptions} {...field('category')} />
        </div>
        <TextField label="Name" {...field('name')} />
        <TextField label="Venue" {...field('venue')} />
        <TextField label="Starts at" type="datetime-local" {...field('startsAt')} />
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField label="Price (₹)" type="number" min={0} step="0.01" {...field('price')} />
          {withSeats && (
            <TextField label="Seats" type="number" min={0} step={1} {...field('seats')} />
          )}
        </div>
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={saving}>
            {submitLabel}
          </Button>
        </div>
      </form>
    </Dialog>
  )
}
