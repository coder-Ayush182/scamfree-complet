const LABEL_CONFIG = {
  critical: { cls: 'badge-critical', text: '🚨 Critical Risk', barColor: '#B91C1C' },
  high: { cls: 'badge-high', text: '⚠️ High Risk', barColor: '#E24B4A' },
  medium: { cls: 'badge-medium', text: '⚡ Medium Risk', barColor: '#BA7517' },
  low: { cls: 'badge-low', text: '🔸 Low Risk', barColor: '#CA8A04' },
  safe: { cls: 'badge-safe', text: '✅ Safe', barColor: '#639922' },
}

function appendFlags(list, symbol, flags, limit) {
  for (const flag of (flags ?? []).slice(0, limit)) {
    const item = document.createElement('li')
    const icon = document.createElement('span')
    icon.textContent = symbol
    item.append(icon, flag)
    list.append(item)
  }
}

async function init() {
  const body = document.getElementById('body')
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
  const url = tab?.url ?? ''
  const supported = /^https?:\/\//i.test(url)
  body.innerHTML = '<div class="url-box"></div><div class="result"></div><button type="button" class="open-btn">Open FraDec</button>'
  body.querySelector('.url-box').textContent = url.length > 90 ? `${url.slice(0, 90)}…` : url
  body.querySelector('button').addEventListener('click', () => {
    const appURL = supported ? `http://127.0.0.1:5173/url?url=${encodeURIComponent(url)}` : 'http://127.0.0.1:5173'
    chrome.tabs.create({ url: appURL })
  })

  const panel = body.querySelector('.result')
  panel.classList.add('loading')
  panel.textContent = supported ? 'Checking this page…' : 'Open a website to check its URL.'
  if (!supported) return

  const result = await chrome.runtime.sendMessage({ type: 'GET_RESULT', tabId: tab.id }).catch(() => null)
  const config = LABEL_CONFIG[result?.risk_label]
  if (!config) {
    panel.textContent = 'Could not check this page. Make sure the FraDec API is running and reopen the popup.'
    return
  }

  panel.classList.remove('loading')
  panel.innerHTML = `
    <span class="badge"></span>
    <div class="score-wrap">
      <div class="score-header">
        <span class="score-label">Fraud risk score</span>
        <span class="score-value"></span>
      </div>
      <div class="bar-bg"><div class="bar-fill"></div></div>
    </div>
    <ul class="flags"></ul>
    <div class="rec"></div>
  `

  const score = Math.min(100, Math.max(0, Number(result.risk_score) || 0))
  const badge = panel.querySelector('.badge')
  badge.classList.add(config.cls)
  badge.textContent = config.text
  const value = panel.querySelector('.score-value')
  value.style.color = config.barColor
  value.textContent = `${Math.round(score)}%`
  const bar = panel.querySelector('.bar-fill')
  bar.style.backgroundColor = config.barColor
  bar.style.width = `${score}%`

  const flags = panel.querySelector('.flags')
  appendFlags(flags, '✗', result.flags, 4)
  appendFlags(flags, '✓', result.safe_flags, 2)
  flags.hidden = !flags.childElementCount
  const recommendation = panel.querySelector('.rec')
  recommendation.classList.toggle('safe', result.risk_label === 'safe')
  recommendation.textContent = result.recommendation ?? ''
  recommendation.hidden = !result.recommendation
}

document.addEventListener('DOMContentLoaded', init)
