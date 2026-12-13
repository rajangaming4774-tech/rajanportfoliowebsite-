// Used only at build time: renders the classic site to HTML for dist/portfolio/index.html.
import { StrictMode } from 'react'
import { renderToString } from 'react-dom/server'
import ClassicSite from './ClassicSite'

export function renderPortfolio() {
  return renderToString(
    <StrictMode>
      <ClassicSite onTerminal={() => {}} />
    </StrictMode>,
  )
}
