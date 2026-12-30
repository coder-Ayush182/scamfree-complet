// Manifest V3 service worker for URL checks and tab badges.
importScripts('links.js')

const API_BASE = 'http://127.0.0.1:8000/api'
const CACHE_TTL_MS = 10 * 60 * 1000
const urlCache = new Map()
const pendingByTab = new Map()
const badges = {
  critical: { text: '⚠', color: '#B91C1C' },
  high: { text: '!', color: '#E24B4A' },
  medium: { text: '?', color: '#BA7517' },
  low: { text: '~', color: '#CA8A04' },
  safe: { text: '✓', color: '#639922' },
}

function getResult(url, tabId) {
  const target = FraDecLinks.scanTarget(url)
  if (!target) return Promise.resolve(null)
  const pending = pendingByTab.get(tabId)
  if (pending?.url === url) return pending.promise

  const check = { url }
  pendingByTab.set(tabId, check)
  check.promise = scanURL(target).then(async result => {
    if (pendingByTab.get(tabId) !== check) return null
    const tab = await chrome.tabs.get(tabId)
    if (tab.url !== url || pendingByTab.get(tabId) !== check) return null

    const badge = badges[result.risk_label]
    if (badge) {
      await chrome.action.setBadgeText({ text: badge.text, tabId })
      await chrome.action.setBadgeBackgroundColor({ color: badge.color, tabId })
    }
    await chrome.tabs.sendMessage(tabId, {
      type: 'URL_SCAN_RESULT',
      url,
      result,
    }).catch(() => {}) // Some browser pages do not allow content scripts.
    return result
  }).catch(() => null).finally(() => {
    if (pendingByTab.get(tabId) === check) pendingByTab.delete(tabId)
  })
  return check.promise
}

async function scanURL(url) {
  const cached = urlCache.get(url)
  if (cached && Date.now() - cached.timestamp < CACHE_TTL_MS) return cached.result

  const response = await fetch(`${API_BASE}/analyze/url`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
    signal: AbortSignal.timeout(10000),
  })
  if (!response.ok) throw new Error(`URL scan failed (${response.status})`)
  const result = await response.json()
  urlCache.delete(url)
  if (urlCache.size >= 256) urlCache.delete(urlCache.keys().next().value)
  urlCache.set(url, { result, timestamp: Date.now() })
  return result
}

function isWebURL(url) {
  return /^https?:\/\//i.test(url ?? '')
}

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status === 'loading' || changeInfo.url) {
    pendingByTab.delete(tabId)
    chrome.action.setBadgeText({ text: '', tabId }).catch(() => {})
    if (changeInfo.url) {
      chrome.tabs.sendMessage(tabId, { type: 'URL_CHANGED', url: changeInfo.url }).catch(() => {})
    }
  }
  if ((changeInfo.status === 'complete' || (changeInfo.url && tab.status === 'complete')) && isWebURL(tab.url)) {
    getResult(tab.url, tabId)
  }
})

chrome.tabs.onRemoved.addListener(tabId => pendingByTab.delete(tabId))

chrome.runtime.onMessage.addListener((message, _sender, sendResponse) => {
  if (message.type !== 'GET_RESULT') return
  chrome.tabs.get(message.tabId).then(tab => (
    isWebURL(tab.url) ? getResult(tab.url, tab.id) : null
  )).then(sendResponse, () => sendResponse(null))
  return true
})
