import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    // Forward API calls to FastAPI in development so no CORS setup is needed.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
