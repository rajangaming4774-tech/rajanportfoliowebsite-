// Entry for /portfolio/: the classic site as its own page, so search engines can index it.
// The build prerenders the HTML (src/classic/prerender.jsx); here React takes it over.
import { StrictMode } from 'react'
import { createRoot, hydrateRoot } from 'react-dom/client'
import './index.css'
import ClassicSite from './classic/ClassicSite'

const playMode = () => {
  window.location.href = '/'
}

const app = (
  <StrictMode>
    <ClassicSite onTerminal={playMode} />
  </StrictMode>
)

const root = document.getElementById('root')
// In the dev server the page is not prerendered, so render from scratch there.
if (root.firstElementChild) hydrateRoot(root, app)
else createRoot(root).render(app)
