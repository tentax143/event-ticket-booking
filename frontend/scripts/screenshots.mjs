// Takes the README's screenshots from an app that is already running (it starts nothing itself).
//
//   node scripts/screenshots.mjs <app URL> [output folder, default docs/screenshots]
//
// DEMO_USER_EMAIL / DEMO_USER_PASSWORD: a normal user with at least one confirmed upcoming
// booking. DEMO_ADMIN_EMAIL / DEMO_ADMIN_PASSWORD: the admin. Best run on the seed-demo events
// (python -m app.cli seed-demo), which include a sold-out event.
//
// It changes no data: forms and dialogs are opened and closed without saving. The one delete it
// confirms is for the user's booked event, which the API always refuses (EVENT_HAS_BOOKINGS).
import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { account, appUrl, fail, launchBrowser, logIn, newPage } from './browser.mjs'

const base = appUrl('node scripts/screenshots.mjs <app URL> [output folder]')
const folder = process.argv[3] ?? fileURLToPath(new URL('../../docs/screenshots/', import.meta.url))
const user = account('DEMO_USER')
const admin = account('DEMO_ADMIN')
const DESKTOP = { width: 1280, height: 800 }
const PHONE = { width: 390, height: 844 }

/** Saves the page (or one element) as `name`.png, with the pointer out of the way. */
async function shoot(page, name, { fullPage = false, element } = {}) {
  await page.mouse.move(0, 0)
  const path = join(folder, `${name}.png`)
  await (element ? element.screenshot({ path }) : page.screenshot({ path, fullPage }))
  console.log(`Saved ${path}`)
}

function goto(page, path) {
  return page.goto(new URL(path, base).href)
}

await mkdir(folder, { recursive: true })
const browser = await launchBrowser()
try {
  // The user's screens.
  const page = await newPage(browser, DESKTOP)
  await goto(page, '/login')
  await page.getByRole('heading', { name: 'Log in' }).waitFor()
  await page.getByLabel('Email').fill(user.email)
  await shoot(page, '01-login')
  await logIn(page, base, user)
  await shoot(page, '02-dashboard', { fullPage: true })

  const filters = page.getByRole('form', { name: 'Search events' })
  await filters.getByLabel('Category').selectOption('concert')
  await filters.getByLabel('Max price (₹)').fill('2000')
  const searched = page.waitForResponse((response) => response.url().includes('/api/events/search'))
  await filters.getByRole('button', { name: 'Search' }).click()
  await searched
  await page.getByRole('article').first().waitFor()
  await shoot(page, '03-dashboard-filtered', { fullPage: true })

  const soldOut = page.getByRole('article').filter({ hasText: 'Sold out' }).first()
  if ((await soldOut.count()) === 0) fail('No sold-out concert under ₹2,000: run seed-demo first.')
  await shoot(page, '05-sold-out-book-disabled', { element: soldOut })

  await filters.getByRole('button', { name: 'Clear' }).click()
  const bookable = page
    .getByRole('article')
    .filter({ has: page.getByRole('button', { name: 'Book', disabled: false }) })
    .first()
  await bookable.getByRole('button', { name: 'Book' }).click()
  const bookingDialog = page.getByRole('dialog')
  await bookingDialog.getByLabel('Tickets').fill('3')
  await shoot(page, '04-booking-dialog-live-total')
  await bookingDialog.getByRole('button', { name: 'Cancel' }).click()

  await page.getByRole('link', { name: 'My bookings' }).click()
  await page.getByRole('button', { name: 'Cancel', exact: true }).first().waitFor()
  await shoot(page, '06-my-bookings')
  const bookedEvent = await page.getByRole('article').first().getByRole('heading').textContent()

  // The admin's screens.
  const adminPage = await newPage(browser, DESKTOP)
  await logIn(adminPage, base, admin)
  await adminPage.getByRole('link', { name: 'Admin' }).click()
  await adminPage.getByRole('article').first().waitFor()
  await shoot(adminPage, '07-admin-events', { fullPage: true })

  await adminPage.getByRole('button', { name: 'New event' }).click()
  const createDialog = adminPage.getByRole('dialog')
  await createDialog.getByLabel('Code').fill('JAZZ-NIGHT')
  await createDialog.getByLabel('Category').selectOption('concert')
  await createDialog.getByLabel('Name').fill('Monsoon Jazz Night')
  await createDialog.getByLabel('Venue').fill('Blue Note Hall, Mumbai')
  await createDialog.getByRole('button', { name: 'Create event' }).focus()
  await shoot(adminPage, '08-admin-create-form')
  await createDialog.getByRole('button', { name: 'Cancel' }).click()

  const bookedRow = adminPage.getByRole('article', { name: bookedEvent })
  await bookedRow.getByRole('button', { name: 'Edit' }).click()
  await adminPage.getByRole('dialog').getByLabel('Name').waitFor()
  await shoot(adminPage, '09-admin-edit-form')
  await adminPage.getByRole('dialog').getByRole('button', { name: 'Cancel' }).click()

  await bookedRow.getByRole('button', { name: 'Delete' }).click()
  const deleteDialog = adminPage.getByRole('dialog')
  await deleteDialog.getByRole('button', { name: 'Delete event' }).click()
  await deleteDialog.getByRole('alert').waitFor()
  await shoot(adminPage, '10-delete-refused-has-bookings')
  await deleteDialog.getByRole('button', { name: 'Close' }).click()

  // A phone.
  const phone = await newPage(browser, PHONE, 2)
  await logIn(phone, base, user)
  await shoot(phone, '11-mobile-dashboard')
  // The filter form fills the first screen on a phone, so also show the cards below it.
  await phone
    .getByRole('article')
    .first()
    .evaluate((card) => card.scrollIntoView())
  await shoot(phone, '12-mobile-events')
} finally {
  await browser.close()
}
