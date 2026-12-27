import { expect, test } from '@playwright/test'

test('opens and reaches the server', async ({ page }) => {
  await page.goto('/')

  await expect(page.getByRole('heading', { name: 'I Have a Quest' })).toBeVisible()
  await expect(page.getByRole('status')).toContainText('The quest board is ready')
})

test('can be installed', async ({ page, request }) => {
  await page.goto('/')
  const href = await page.locator('link[rel="manifest"]').getAttribute('href')
  const manifest = await (await request.get(href!)).json()

  expect(manifest.display).toBe('standalone')
  for (const icon of manifest.icons) {
    const response = await request.get(icon.src)
    expect(response.ok()).toBe(true)
    expect(response.headers()['content-type']).toBe('image/png')
  }
})

test('still opens without a connection', async ({ page, context }) => {
  await page.goto('/')
  await page.evaluate(() => navigator.serviceWorker.ready)
  await page.reload()

  await context.setOffline(true)
  await page.reload()

  await expect(page.getByRole('heading', { name: 'I Have a Quest' })).toBeVisible()
  await expect(page.getByRole('status')).toContainText("Can't reach the quest board")
})
