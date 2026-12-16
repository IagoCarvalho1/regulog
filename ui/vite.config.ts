import { fileURLToPath, URL } from 'node:url'
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// The build is committed into the Python package so `regulog ui` needs no Node.
const outDir = fileURLToPath(
  new URL('../packages/regulog-server/src/regulog_server/ui/static', import.meta.url),
)
const api = 'http://127.0.0.1:8765'

export default defineConfig({
  base: '/ui/',
  plugins: [vue(), tailwindcss()],
  build: {
    outDir,
    emptyOutDir: true,
    sourcemap: false,
    // One CSS and one JS file with content hashes: identical sources give identical output.
    cssCodeSplit: false,
    rollupOptions: { output: { manualChunks: undefined } },
  },
  server: {
    port: 5173,
    proxy: { '/v1': api, '/docs': api, '/redoc': api, '/openapi.json': api },
  },
})
