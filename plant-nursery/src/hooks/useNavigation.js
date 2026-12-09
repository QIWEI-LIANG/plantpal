import { useSyncExternalStore } from 'react'
const pages = new Set(['home', 'plants', 'reminders', 'guides', 'identify', 'friends', 'forum', 'notifications', 'settings', 'auth'])
const subscribe = callback => {
  window.addEventListener('popstate', callback)
  window.addEventListener('hashchange', callback)
  window.addEventListener('plantpal:navigate', callback)
  return () => {
    window.removeEventListener('popstate', callback)
    window.removeEventListener('hashchange', callback)
    window.removeEventListener('plantpal:navigate', callback)
  }
}
export function navigate(values, replace = false) {
  const params = new URLSearchParams(window.location.hash.slice(1))
  for (const [key, value] of Object.entries(values)) {
    if (value === null || value === undefined || value === '') params.delete(key)
    else params.set(key, value)
  }
  const url = '#' + params.toString()
  if (url !== window.location.hash) window.history[replace ? 'replaceState' : 'pushState'](null, '', url)
  window.dispatchEvent(new Event('plantpal:navigate'))
}
export default function useNavigation() {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash)
  const params = new URLSearchParams(hash.slice(1))
  return { page: pages.has(params.get('page')) ? params.get('page') : 'home',
    view: params.get('view') === 'caretaker' ? 'caretaker' : 'owner',
    plant: /^[0-9a-f-]{36}$/i.test(params.get('plant') || '') ? params.get('plant') : null,
    guide: /^\d+$/.test(params.get('guide') || '') ? params.get('guide') : null,
    section: ['pending', 'history'].includes(params.get('section')) ? params.get('section') : null,
    custom: params.get('add') === 'custom' }
}
