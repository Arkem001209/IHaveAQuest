import { expect, test, type Page } from '@playwright/test'

import { points, twoPeople } from './people'

test.describe.configure({ mode: 'serial' })

let sam: Page
let alex: Page

test.beforeAll(async ({ browser }) => {
  ;({ sam, alex } = await twoPeople(browser))
})

test.afterAll(async () => {
  await sam?.context().close()
  await alex?.context().close()
})

test('a quest goes from the map to a heart', async () => {
  const title = `Fix the shelf ${Date.now()}`
  const before = await points(alex, 'Alex')

  await sam.goto('/new')
  await sam.locator('.maplibregl-canvas').click({ position: { x: 200, y: 200 } })
  await expect(sam.getByText('Pinned on the map')).toBeVisible()
  await sam.getByLabel('What do you need?').fill(title)
  await sam.getByLabel('Note').fill('It wobbles')
  await sam.getByRole('button', { name: 'Send quest' }).click()
  await expect(sam.getByRole('button', { name: `${title}, for Alex` })).toBeVisible()

  await alex.goto('/')
  await alex.getByRole('link', { name: /Waiting for you/ }).click()
  await alex.getByRole('link', { name: title }).click()
  await expect(alex.getByText('It wobbles')).toBeVisible()
  await alex.getByRole('button', { name: 'Accept' }).click()
  await alex.getByRole('button', { name: 'Mark done' }).click()
  await expect(alex.getByRole('heading', { name: 'Quest complete!' })).toBeVisible()
  await expect(alex.getByText("Done on time, so that's 2 points.")).toBeVisible()
  expect(await points(alex, 'Alex')).toBe(before + 2)

  await sam.goto('/list')
  await sam.getByRole('link', { name: title }).click()
  await sam.getByRole('button', { name: 'Send Alex a heart' }).click()
  await expect(sam.getByText('Heart sent to Alex')).toBeVisible()
  await sam.goto('/')
  await expect(sam.getByRole('link', { name: `${title}, done` })).toBeVisible()
})

test('a change waits for the other person to agree', async () => {
  const title = `Water the plants ${Date.now()}`
  await alex.goto('/new')
  await alex.getByLabel('What do you need?').fill(title)
  await alex.getByRole('button', { name: 'Both of us' }).click()
  await alex.getByRole('button', { name: 'Send quest' }).click()

  await sam.goto('/list')
  await sam.getByRole('link', { name: title }).click()
  await sam.getByRole('button', { name: 'Accept' }).click()
  await sam.getByRole('link', { name: 'Ask to change' }).click()
  await sam.getByLabel('Note').fill('And the herbs')
  await sam.getByLabel('Reason').fill('They look dry')
  await sam.getByRole('button', { name: 'Send to Alex' }).click()
  await expect(sam.getByText('You asked to change this')).toBeVisible()

  await alex.goto('/list')
  await alex.getByRole('link', { name: title }).click()
  await expect(alex.getByText('They look dry')).toBeVisible()
  await expect(alex.getByText('And the herbs')).toBeVisible()
  await alex.getByRole('button', { name: 'Accept change' }).click()

  await alex.getByRole('link', { name: title }).click()
  await expect(alex.getByText('And the herbs')).toBeVisible()
})

test('the list can still be read without a signal', async () => {
  const title = `Return the books ${Date.now()}`
  await sam.goto('/new')
  await sam.getByLabel('What do you need?').fill(title)
  await sam.getByRole('button', { name: 'Send quest' }).click()
  await sam.getByRole('link', { name: 'List' }).click()
  await expect(sam.getByRole('link', { name: title })).toBeVisible()

  await sam.route('**/api/**', (route) => route.abort())
  await sam.goto('/')

  await expect(sam.getByText('No signal.')).toBeVisible()
  await expect(sam).toHaveURL('/list')
  await expect(sam.getByRole('link', { name: title })).toBeVisible()
  await expect(sam.getByRole('button', { name: 'Back when you have signal' })).toBeDisabled()
  await sam.unroute('**/api/**')
})
