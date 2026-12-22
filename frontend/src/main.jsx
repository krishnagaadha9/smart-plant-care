import '@fontsource-variable/figtree'
import '@fontsource-variable/petrona'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import ErrorPage from './ErrorPage.jsx'
import Gate from './Gate.jsx'
import './index.css'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ErrorPage>
      <Gate />
    </ErrorPage>
  </StrictMode>,
)
