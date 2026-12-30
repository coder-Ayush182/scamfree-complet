// Never store private pages, API responses, scans or authentication links.
self.addEventListener('fetch', event => {
  const request = event.request
  const url = new URL(request.url)
  if (request.mode !== 'navigate' || url.origin !== self.location.origin || url.pathname.startsWith('/api/')) return
  event.respondWith(fetch(request).catch(() => new Response(
    '<!doctype html><html lang="en"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FraDec offline</title><body style="background:#060913;color:white;font:16px system-ui;padding:10vh 7vw"><h1 style="color:#78f5c4">FraDec</h1><h2>You’re offline</h2><p>Connect to the internet to sign in or run a scan.</p><button style="padding:14px 24px;font:inherit;border-radius:12px;background:#78f5c4" onclick="location.reload()">Try again</button></body></html>',
    { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' } }
  )))
})
