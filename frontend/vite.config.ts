import vue from '@vitejs/plugin-vue'
import { VitePWA } from 'vite-plugin-pwa'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [
    vue(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['icon.svg', 'apple-touch-icon.png'],
      manifest: {
        id: '/',
        name: 'I Have a Quest',
        short_name: 'Quests',
        description: 'Quests we send each other',
        lang: 'en',
        display: 'standalone',
        start_url: '/',
        background_color: '#2b2350',
        theme_color: '#2b2350',
        icons: [
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // The API must always be reached over the network, never answered with the app shell.
        navigateFallbackDenylist: [/^\/api\//],
        globPatterns: ['**/*.{js,mjs,css,html,woff2}'],
      },
    }),
  ],
  server: {
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.ts'],
  },
})
