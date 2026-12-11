// UI-09: on a phone, no screen may scroll sideways or push anything off-screen. jsdom does no
// layout, so this checks the real app in Chrome at 375 and 390 px wide.
//
//   node scripts/check-mobile.mjs <app URL> [screenshot folder]
//
// DEMO_USER_EMAIL / DEMO_USER_PASSWORD: a normal user with at least one confirmed upcoming
// booking. DEMO_ADMIN_EMAIL / DEMO_ADMIN_PASSWORD: the admin. Nothing is changed: every dialog is
// opened and closed without confirming. Exits 1 and lists the problems if any screen overflows.
import { mkdir } from 'node:fs/promises'
import { join } from 'node:path'
import { account, appUrl, launchBrowser, logIn, newPage } from './browser.mjs'

const WIDTHS = [375, 390]
const base = appUrl('node scripts/check-mobile.mjs <app URL> [screenshot folder]')
const shots = process.argv[3]
const user = account('DEMO_USER')
const admin = account('DEMO_ADMIN')
const problems = []

/** Runs in the page: everything that runs off-screen, or scrolls sideways inside a box. */
function findOverflow() {
  const width = document.documentElement.clientWidth
  const describe = (element) => {
    const text = (element.getAttribute('aria-label') || element.textContent || '')
      .replace(/\s+/g, ' ')
      .trim()
      .slice(0, 40)
    return `<${element.tagName.toLowerCase()}> "${text}"`
  }
  const found = []
  if (document.documentElement.scrollWidth > width) {
    found.push(`the page is ${document.documentElement.scrollWidth} px wide`)
  }
  for (const element of document.body.querySelectorAll('*')) {
    const box = element.getBoundingClientRect()
    // Zero-size and 1 px boxes are hidden or screen-reader-only text.
    if (box.width <= 1 || box.height <= 1) continue
    if (box.left < -0.5 || box.right > width + 0.5) {
      found.push(`${describe(element)} spans ${Math.round(box.left)}–${Math.round(box.right)} px`)
    } else if (
      !['INPUT', 'SELECT', 'TEXTAREA'].includes(element.tagName) &&
      ['auto', 'scroll'].includes(getComputedStyle(element).overflowX) &&
      element.scrollWidth > element.clientWidth + 1
    ) {
      found.push(`${describe(element)} scrolls sideways`)
    }
  }
  return found
}

async function check(page, width, screen) {
  const found = await page.evaluate(findOverflow)
  problems.push(...found.slice(0, 5).map((problem) => `${width} px, ${screen}: ${problem}`))
  if (shots) await page.screenshot({ path: join(shots, `${width}-${screen}.png`), fullPage: true })
}

/** Opens a dialog with `open`, checks it, then leaves it with the button named `leave`. */
async function checkDialog(page, width, screen, open, leave) {
  await open()
  const dialog = page.getByRole('dialog')
  await dialog.waitFor()
  await check(page, width, screen)
  await dialog.getByRole('button', { name: leave, exact: true }).click()
  await dialog.waitFor({ state: 'detached' })
}

if (shots) await mkdir(shots, { recursive: true })
const browser = await launchBrowser()
try {
  for (const width of WIDTHS) {
    const viewport = { width, height: 812 }

    const visitor = await newPage(browser, viewport)
    for (const [path, heading] of [
      ['/login', 'Log in'],
      ['/register', 'Create an account'],
    ]) {
      await visitor.goto(new URL(path, base).href)
      await visitor.getByRole('heading', { name: heading }).waitFor()
      await check(visitor, width, path.slice(1))
    }

    const page = await newPage(browser, viewport)
    await logIn(page, base, user)
    await check(page, width, 'dashboard')
    const bookable = page.getByRole('article').filter({
      has: page.getByRole('button', { name: 'Book', disabled: false }),
    })
    await checkDialog(
      page,
      width,
      'booking-dialog',
      () => bookable.first().getByRole('button', { name: 'Book' }).click(),
      'Cancel',
    )
    await page.getByRole('link', { name: 'My bookings' }).click()
    await page.getByRole('heading', { name: 'My bookings' }).waitFor()
    const cancel = page.getByRole('button', { name: 'Cancel', exact: true }).first()
    await cancel.waitFor()
    await check(page, width, 'my-bookings')
    await checkDialog(page, width, 'cancel-dialog', () => cancel.click(), 'Keep booking')
    await page.goto(new URL('/no-such-page', base).href)
    await page.getByRole('link').first().waitFor()
    await check(page, width, 'not-found')

    const adminPage = await newPage(browser, viewport)
    await logIn(adminPage, base, admin)
    await adminPage.getByRole('link', { name: 'Admin' }).click()
    await adminPage.getByRole('heading', { name: 'Manage events' }).waitFor()
    const row = adminPage.getByRole('article').first()
    await row.waitFor()
    await check(adminPage, width, 'admin')
    const newEvent = () => adminPage.getByRole('button', { name: 'New event' }).click()
    await checkDialog(adminPage, width, 'admin-create', newEvent, 'Cancel')
    const rowButton = (name) => () => row.getByRole('button', { name, exact: true }).click()
    await checkDialog(adminPage, width, 'admin-edit', rowButton('Edit'), 'Cancel')
    await checkDialog(adminPage, width, 'admin-add-seats', rowButton('Add seats'), 'Cancel')
    await checkDialog(adminPage, width, 'admin-delete', rowButton('Delete'), 'Keep event')
  }
} finally {
  await browser.close()
}

if (problems.length > 0) {
  console.error(`Horizontal overflow found:\n- ${problems.join('\n- ')}`)
  process.exit(1)
}
console.log(`No horizontal overflow at ${WIDTHS.join(' or ')} px on any screen.`)
