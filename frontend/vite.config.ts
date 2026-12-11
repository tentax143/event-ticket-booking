import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

// Dates are shown in the viewer's local time; tests pin one zone (IST, no daylight saving) so
// expected strings and local-day bounds are the same on every machine and in CI.
process.env.TZ = 'Asia/Kolkata'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Locally the API runs on uvicorn's default port; proxying keeps the browser on one origin.
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.ts'],
    coverage: { include: ['src/**'], exclude: ['src/test/**', 'src/main.tsx'] },
  },
})
