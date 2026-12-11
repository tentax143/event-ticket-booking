const rupees = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
const weekday = new Intl.DateTimeFormat('en-IN', { weekday: 'short' })
const dateAndTime = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short' })

/** Money in paise as rupees, e.g. 150050 → "₹1,500.50". Paise are whole, so this is exact. */
export function formatMoney(paise: number): string {
  return rupees.format(paise / 100)
}

/** UI-02: an ISO instant in the viewer's local time, e.g. "Wed, 10 Mar 2027, 7:30 pm". */
export function formatDateTime(iso: string): string {
  const moment = new Date(iso)
  return `${weekday.format(moment)}, ${dateAndTime.format(moment)}`
}

/** A category as a label, e.g. "concert" → "Concert". */
export function categoryLabel(category: string): string {
  return category.charAt(0).toUpperCase() + category.slice(1)
}
