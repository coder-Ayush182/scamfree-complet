// FraDec Content Script
// Listens for risk results from the background worker and shows a warning banner.

chrome.runtime.onMessage.addListener((msg) => {
  if (msg.url !== location.href || !document.body) return
  const currentBanner = document.getElementById('fradec-banner')
  if (msg.type === 'URL_CHANGED') {
    if (currentBanner && currentBanner.dataset.url !== msg.url) currentBanner.remove()
    return
  }
  if (msg.type !== 'URL_SCAN_RESULT') return
  if (currentBanner?.dataset.url === msg.url) return
  currentBanner?.remove()
  if (['high', 'critical'].includes(msg.result.risk_label)) {
    showBanner(msg.url, msg.result)
  }
})

function showBanner(url, { risk_score, flags }) {
  const banner = document.createElement('div')
  banner.id = 'fradec-banner'
  banner.dataset.url = url
  banner.style.cssText = `
    position: fixed; top: 0; left: 0; right: 0; z-index: 2147483647;
    background: #7F1D1D; color: white; padding: 12px 20px;
    font-family: system-ui, sans-serif; font-size: 14px;
    display: flex; align-items: center; justify-content: space-between;
    box-shadow: 0 2px 12px rgba(0,0,0,0.3);
  `

  const topFlag = (flags && flags[0]) ? `— ${flags[0]}` : ''

  banner.innerHTML = `
    <div style="display:flex;align-items:center;gap:10px">
      <span style="font-size:20px">🚨</span>
      <div>
        <strong>FraDec Warning: ${Math.round(risk_score)}% risk detected</strong>
        <span data-flag style="opacity:0.8;margin-left:8px;font-size:13px"></span>
      </div>
    </div>
    <div style="display:flex;gap:8px;align-items:center">
      <a target="_blank" rel="noopener noreferrer"
         style="background:white;color:#7F1D1D;padding:5px 12px;border-radius:6px;font-size:13px;font-weight:600;text-decoration:none">
        Open URL checker
      </a>
      <button type="button" aria-label="Dismiss warning"
              style="background:transparent;border:none;color:white;cursor:pointer;font-size:18px;padding:0 4px">
        ✕
      </button>
    </div>
  `

  banner.querySelector('[data-flag]').textContent = topFlag
  banner.querySelector('a').href = `http://127.0.0.1:5173/url?url=${encodeURIComponent(url)}`
  banner.querySelector('button').addEventListener('click', () => banner.remove())
  document.body.prepend(banner)
}
