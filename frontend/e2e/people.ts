import { expect, type Browser, type Page } from '@playwright/test'

import { useFakeStreets } from './fake-streets'

const SETUP_CODE = process.env.SETUP_CODE ?? 'a-setup-code-for-tests'
const PASSWORD = 'correct horse battery'

/** Opens the app on another person's phone. */
async function phone(browser: Browser): Promise<Page> {
  // A service worker would hide requests from the pretend street map.
  const context = await browser.newContext({ serviceWorkers: 'block' })
  await useFakeStreets(context)
  return context.newPage()
}

async function signIn(page: Page, email: string) {
  await page.goto('/sign-in')
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Password').fill(PASSWORD)
  await page.getByRole('button', { name: 'Sign in' }).click()
  await expect(page.getByRole('link', { name: 'Ask for a quest' })).toBeVisible()
}

/** Two signed-in people. The first run creates their accounts, and a retry signs them in. */
export async function twoPeople(browser: Browser): Promise<{ sam: Page; alex: Page }> {
  const sam = await phone(browser)
  const alex = await phone(browser)
  const state = await (await sam.request.get('/api/auth/state')).json()

  if (state.needs_first_account) {
    await sam.goto('/')
    await expect(sam.getByRole('heading', { name: 'Start your map' })).toBeVisible()
    await sam.getByLabel('Setup code').fill(SETUP_CODE)
    await sam.getByLabel('Your name').fill('Sam')
    await sam.getByLabel('Email').fill('sam@example.com')
    await sam.getByLabel('Choose a password').fill(PASSWORD)
    await sam.getByRole('button', { name: 'Create account' }).click()
    await expect(sam.getByText('Give them this code')).toBeVisible()
  } else {
    await signIn(sam, 'sam@example.com')
  }

  const me = await (await sam.request.get('/api/me')).json()
  if (me.invite_code) {
    await alex.goto('/join')
    await alex.getByLabel('Invite code').fill(me.invite_code)
    await alex.getByLabel('Your name').fill('Alex')
    await alex.getByLabel('Email').fill('alex@example.com')
    await alex.getByLabel('Choose a password').fill(PASSWORD)
    await alex.getByRole('button', { name: 'Join the map' }).click()
    await expect(alex.getByRole('link', { name: 'Ask for a quest' })).toBeVisible()
  } else {
    await signIn(alex, 'alex@example.com')
  }
  await sam.goto('/')
  return { sam, alex }
}

/** Alex's points this month, as the leaderboard shows them. */
export async function points(page: Page, name: string): Promise<number> {
  await page.goto('/scores')
  const block = page.getByRole('listitem').filter({ hasText: name }).first()
  return Number(await block.getByRole('strong').textContent())
}
