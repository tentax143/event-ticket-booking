const AMOUNT = /^(\d*)(?:\.(\d{1,2}))?$/

/**
 * Rupees typed by a person (e.g. "1500.50") as whole paise, or null if it is not an amount.
 *
 * Parsed as digits rather than through floats, which would turn "19.99" into 1998.999… paise.
 */
export function rupeesToPaise(text: string): number | null {
  const match = AMOUNT.exec(text.trim())
  if (!match) return null
  const [, whole, fraction = ''] = match
  if (whole === '' && fraction === '') return null
  return Number(whole || '0') * 100 + Number(fraction.padEnd(2, '0'))
}
