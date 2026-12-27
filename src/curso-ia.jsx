import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/globals.css'
import CursoIA from './pages/CursoIA.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <CursoIA />
  </StrictMode>,
)
