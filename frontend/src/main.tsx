import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { CssBaseline } from '@mui/material'
import { ThemeProvider, createTheme } from '@mui/material/styles'
import './index.css'
import App from './App.tsx'

const theme = createTheme({
  shape: {
    borderRadius: 20,
  },
  palette: {
    mode: 'light',
    primary: {
      main: '#005ac2',
    },
    secondary: {
      main: '#6750a4',
    },
    background: {
      default: '#f7f7fb',
      paper: '#ffffff',
    },
  },
  typography: {
    fontFamily: '"Roboto Flex","Roboto","Helvetica","Arial",sans-serif',
    h3: {
      fontWeight: 600,
      letterSpacing: '-0.03em',
    },
    h5: {
      fontWeight: 600,
    },
    h6: {
      fontWeight: 600,
    },
  },
})

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <App />
    </ThemeProvider>
  </StrictMode>,
)
