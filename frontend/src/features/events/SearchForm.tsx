import { useState, type FormEvent } from 'react'
import { CATEGORIES } from '../../api/types'
import { Button } from '../../components/Button'
import { SelectField } from '../../components/SelectField'
import { TextField } from '../../components/TextField'
import { categoryLabel } from '../../lib/format'
import { NO_FILTERS, type EventFilters } from '../../lib/search'

const categoryOptions = [
  { value: '', label: 'Any category' },
  ...CATEGORIES.map((category) => ({ value: category, label: categoryLabel(category) })),
]

/** UI-03: the filter panel; blank fields are simply not used. */
export function SearchForm({
  onSearch,
  onClear,
}: {
  onSearch: (filters: EventFilters) => void
  onClear: () => void
}) {
  const [filters, setFilters] = useState<EventFilters>(NO_FILTERS)

  function field(key: keyof EventFilters) {
    return {
      value: filters[key],
      onChange: (event: { target: { value: string } }) =>
        setFilters((current) => ({ ...current, [key]: event.target.value })),
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onSearch(filters)
  }

  function clear() {
    setFilters(NO_FILTERS)
    onClear()
  }

  return (
    <form
      onSubmit={submit}
      aria-label="Search events"
      className="grid gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm sm:grid-cols-2 lg:grid-cols-6"
    >
      <TextField label="Name" className="lg:col-span-2" {...field('name')} />
      <TextField label="Venue" className="lg:col-span-2" {...field('venue')} />
      <SelectField
        label="Category"
        className="lg:col-span-2"
        options={categoryOptions}
        {...field('category')}
      />
      <div className="grid grid-cols-2 gap-3 lg:col-span-2">
        <TextField label="From" type="date" {...field('dateFrom')} />
        <TextField label="To" type="date" {...field('dateTo')} />
      </div>
      <TextField label="Min price (₹)" type="number" min={0} step="0.01" {...field('priceMin')} />
      <TextField label="Max price (₹)" type="number" min={0} step="0.01" {...field('priceMax')} />
      <div className="flex items-end gap-2 sm:col-span-2">
        <Button type="submit">Search</Button>
        <Button variant="secondary" onClick={clear}>
          Clear
        </Button>
      </div>
    </form>
  )
}
