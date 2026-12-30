import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './index.css'
import './dashboard.css'
import './scanners.css'
import './support.css'
import './mobile.css'

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    void navigator.serviceWorker.register('/sw.js').catch(() => console.warn('Offline page unavailable'))
  })
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)
