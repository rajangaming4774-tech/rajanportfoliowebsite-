import { readFile, writeFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import process from 'node:process'
import react from '@vitejs/plugin-react'
import { createServer, defineConfig } from 'vite'

const root = fileURLToPath(new URL('.', import.meta.url))

// After the build, renders the classic site into dist/portfolio/index.html so the page
// carries its full text in the HTML itself. Search engines then index it without having
// to run the JavaScript, and the browser shows content before the script loads.
function prerenderPortfolio() {
  return {
    name: 'prerender-portfolio',
    apply: 'build',
    async closeBundle() {
      const file = `${root}dist/portfolio/index.html`
      const vite = await createServer({
        root,
        configFile: false,
        plugins: [react()],
        logLevel: 'error',
        appType: 'custom',
        server: { middlewareMode: true, watch: null },
      })
      try {
        const { renderPortfolio } = await vite.ssrLoadModule('/src/classic/prerender.jsx')
        const html = await readFile(file, 'utf8')
        if (!html.includes('<!--app-html-->')) throw new Error('portfolio/index.html has no <!--app-html--> marker')
        await writeFile(file, html.replace('<!--app-html-->', renderPortfolio()))
      } finally {
        await vite.close()
      }
    },
  }
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), prerenderPortfolio()],
  server: {
    // Preview tooling assigns a free port via PORT.
    port: Number(process.env.PORT) || 5174,
    // The project lives in OneDrive, whose sync can hide file changes from the
    // native watcher (the dev server then serves stale code). Polling is reliable.
    watch: { usePolling: true, interval: 300 },
  },
  build: {
    // The physics engine bundles its wasm (~3 MB) and loads only with the 3D world.
    chunkSizeWarningLimit: 3500,
    rolldownOptions: {
      // Two pages: the game at / and the plain, indexable portfolio at /portfolio/.
      input: {
        main: `${root}index.html`,
        portfolio: `${root}portfolio/index.html`,
      },
      output: {
        codeSplitting: {
          groups: [
            { name: 'react', test: /node_modules[/\\](react|react-dom|scheduler)[/\\]/, priority: 40 },
            { name: 'rapier', test: /node_modules[/\\]@dimforge/, priority: 30 },
            { name: 'three', test: /node_modules[/\\]three[/\\]/, priority: 20 },
          ],
        },
      },
    },
  },
})
