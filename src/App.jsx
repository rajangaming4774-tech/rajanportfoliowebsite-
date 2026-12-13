import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import Terminal from './terminal/Terminal'
import ClassicSite from './classic/ClassicSite'
import ErrorBoundary from './ErrorBoundary'

// The 3D world (three.js + physics) is the heavy part, so it loads only when needed.
const World = lazy(() => import('./world/World'))
// The cinematic opening (a golden-hour landscape) plays between the terminal and the world.
const Opening = lazy(() => import('./opening/Opening'))

// Stages: 'terminal' → 'opening' (cinematic) → 'world' (the game), or 'classic' (plain site).
// The classic site also lives at /portfolio/ as its own prerendered page for search engines;
// opening it from here shows that address, so a copied link points at the indexable page.
// Old #classic links still open the classic site directly.
const CLASSIC_PATH = '/portfolio/'
const initialStage = () => (window.location.hash === '#classic' ? 'classic' : 'terminal')

const TERMINAL_EXIT_MS = 900 // matches the crt-off animation

export default function App() {
  const [stage, setStage] = useState(initialStage)

  useEffect(() => {
    const url = stage === 'classic' ? CLASSIC_PATH : '/'
    if (`${window.location.pathname}${window.location.hash}` !== url) {
      history.replaceState(null, '', url)
    }
    window.scrollTo(0, 0)
  }, [stage])

  // A #classic link opened in a tab that already has the site open (the page doesn't
  // reload on a hash change) should still switch to the classic site.
  useEffect(() => {
    const onHash = () => {
      if (window.location.hash === '#classic') setStage('classic')
    }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  const enterWorld = useCallback(() => {
    // Start downloading the opening while the terminal animation plays.
    import('./opening/Opening').catch(() => {})
    setTimeout(() => setStage('opening'), TERMINAL_EXIT_MS)
  }, [])
  const startWorld = useCallback(() => setStage('world'), [])
  const openClassic = useCallback(() => setStage('classic'), [])
  const openTerminal = useCallback(() => setStage('terminal'), [])

  if (stage === 'classic') return <ClassicSite onTerminal={openTerminal} />
  if (stage === 'opening') {
    return (
      <ErrorBoundary onClassic={openClassic} onTerminal={openTerminal}>
        <Suspense fallback={<div className="app-loading">Riding in…</div>}>
          <Opening onEnter={startWorld} />
        </Suspense>
      </ErrorBoundary>
    )
  }
  if (stage === 'world') {
    return (
      <ErrorBoundary onClassic={openClassic} onTerminal={openTerminal}>
        <Suspense fallback={<div className="app-loading">Boarding the flight…</div>}>
          <World onTerminal={openTerminal} onClassic={openClassic} />
        </Suspense>
      </ErrorBoundary>
    )
  }
  return <Terminal onEnter={enterWorld} onClassic={openClassic} />
}
