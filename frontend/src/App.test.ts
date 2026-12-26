import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, expect, test, vi } from 'vitest'

import App from './App.vue'

const healthy = () => Response.json({ status: 'ok', version: 'abc1234def' })

afterEach(() => vi.unstubAllGlobals())

test('says the quest board is ready when the server answers', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(healthy()))

  const app = mount(App)
  expect(app.text()).toContain('Finding the quest board')
  await flushPromises()

  expect(app.text()).toContain('The quest board is ready')
  expect(app.text()).toContain('Version abc1234')
})

test('lets you try again when the server is down', async () => {
  vi.stubGlobal(
    'fetch',
    vi
      .fn()
      .mockResolvedValueOnce(new Response('', { status: 503 }))
      .mockResolvedValueOnce(healthy()),
  )

  const app = mount(App)
  await flushPromises()
  expect(app.text()).toContain("Can't reach the quest board")

  await app.get('button').trigger('click')
  await flushPromises()
  expect(app.text()).toContain('The quest board is ready')
})
