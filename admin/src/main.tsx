import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { MantineProvider, createTheme } from '@mantine/core'
import '@mantine/core/styles.css'
import App from './App.tsx'

const tema = createTheme({
  primaryColor: 'teal',
  fontFamily: 'Inter, system-ui, -apple-system, "Segoe UI", Roboto, sans-serif',
  defaultRadius: 'md',
})

const kok = document.getElementById('root')
if (!kok) throw new Error('#root öğesi bulunamadı')

createRoot(kok).render(
  <StrictMode>
    <MantineProvider theme={tema}>
      <App />
    </MantineProvider>
  </StrictMode>,
)
