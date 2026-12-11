// Helpers shared by the browser scripts. They drive an app that is already running (the URL is the
// first argument) and start nothing themselves.
import { chromium } from 'playwright-core'

/** Stops the script with a message, without a stack trace. */
export function fail(message) {
  console.error(message)
  process.exit(2)
}

/** The running app's base URL, from the first command-line argument. */
export function appUrl(usage) {
  const url = process.argv[2]
  if (!url || !URL.canParse(url)) fail(`Usage: ${usage}`)
  return new URL(url)
}

/** The account in `${prefix}_EMAIL` and `${prefix}_PASSWORD`, e.g. DEMO_USER_EMAIL. */
export function account(prefix) {
  const email = process.env[`${prefix}_EMAIL`]
  const password = process.env[`${prefix}_PASSWORD`]
  if (!email || !password) fail(`Set ${prefix}_EMAIL and ${prefix}_PASSWORD.`)
  return { email, password }
}

/**
 * Chromium, without downloading one: playwright-core drives the installed Google Chrome, or the
 * Chromium-based browser at CHROMIUM_PATH.
 */
export function launchBrowser() {
  const executablePath = process.env.CHROMIUM_PATH
  return chromium.launch(executablePath ? { executablePath } : { channel: 'chrome' })
}

/** A fresh, logged-out page: Indian locale and time zone, so money and times read as in India. */
export async function newPage(browser, viewport, deviceScaleFactor = 1) {
  const context = await browser.newContext({
    viewport,
    deviceScaleFactor,
    locale: 'en-IN',
    timezoneId: 'Asia/Kolkata',
  })
  return context.newPage()
}

/** Logs in through the login form and waits for the dashboard. */
export async function logIn(page, base, { email, password }) {
  await page.goto(new URL('/login', base).href)
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(password)
  await page.getByRole('button', { name: 'Log in' }).click()
  await page.getByRole('heading', { name: 'Upcoming events' }).waitFor()
  await page.getByRole('article').first().waitFor()
}
