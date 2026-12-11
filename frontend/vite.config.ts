import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'
import { apiProxyTarget } from './config/apiProxy.ts'

// Dates are shown in the viewer's local time; tests pin one zone (IST, no daylight saving) so
// expected strings and local-day bounds are the same on every machine and in CI.
process.env.TZ = 'Asia/Kolkata'

export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss()],
  server: {
    // Proxying keeps the browser on one origin. The API's address comes from API_PROXY_TARGET (the
    // environment or frontend/.env.local; the empty prefix lets loadEnv read non-VITE_ names, which
    // never reach the bundle) and defaults to uvicorn's http://localhost:8000.
    proxy: { '/api': apiProxyTarget(loadEnv(mode, process.cwd(), '')) },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    coverage: { include: ['src/**'], exclude: ['src/test/**', 'src/main.tsx'] },
  },
}))
