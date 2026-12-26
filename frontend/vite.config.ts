import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const target = loadEnv('development', '.', 'API_TARGET').API_TARGET
const backend = target || 'http://127.0.0.1:8000'
const proxy = { '/api': backend, '/docs': backend, '/openapi.json': backend }

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { watch: { usePolling: !!target, interval: 350 }, host: '127.0.0.1', port: 5173, strictPort: true, proxy },
  preview: { host: '127.0.0.1', proxy },
})
