// Shared by the service worker, popup and warning banner.
const FraDecLinks = (() => {
  const app = 'http://localhost:5173'
  const localHosts = new Set(['localhost', '127.0.0.1', '[::1]'])

  function scanTarget(value) {
    let url
    try { url = new URL(value) } catch { return null }
    if (!['http:', 'https:'].includes(url.protocol)) return null
    if (localHosts.has(url.hostname) && ['5173', '8000'].includes(url.port)) return null
    // A reset or OAuth callback can contain a one-time credential.
    if (url.hostname === 'accounts.google.com' || url.username || url.password) return null
    for (const name of url.searchParams.keys()) {
      if (/^(?:code|token|access_token|id_token|refresh_token|password|session|auth)$/i.test(name)) return null
    }
    url.hash = ''
    return url.href
  }

  function openTarget(value) {
    const target = scanTarget(value)
    return target ? app + '/url?url=' + encodeURIComponent(target) : app
  }

  return { scanTarget, openTarget }
})()
