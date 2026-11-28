import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

function loadPortsConfig() {
  const defaults = { backend_host: '127.0.0.1', backend_port: 8000, frontend_port: 5173 }
  try {
    const configPath = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../config/ports.json')
    if (fs.existsSync(configPath)) {
      const parsed = JSON.parse(fs.readFileSync(configPath, 'utf-8'))
      return { ...defaults, ...parsed }
    }
  } catch {
    // Fallback ke default jika config/ports.json tidak dapat dibaca
  }
  return defaults
}

const ports = loadPortsConfig()
const backendPort = Number(process.env.COFFEE_BACKEND_PORT || process.env.APP_PORT || ports.backend_port) || 8000
const frontendPort = Number(process.env.COFFEE_FRONTEND_PORT || process.env.VITE_PORT || ports.frontend_port) || 5173
const backendTarget = `http://${ports.backend_host || '127.0.0.1'}:${backendPort}`
const proxyPrefixes = ['/api', '/uploads', '/inv', '/db-test', '/panduan', '/admin-tools']
const proxy = Object.fromEntries(
  proxyPrefixes.map((prefix) => [prefix, { target: backendTarget, changeOrigin: true }])
)

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: '0.0.0.0',
    port: frontendPort,
    strictPort: true,
    proxy,
  },
})
