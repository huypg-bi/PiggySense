// A hash router is all four screens need, and it works on any static host.
import { useSyncExternalStore } from 'react'

const subscribe = (callback) => {
  window.addEventListener('hashchange', callback)
  return () => window.removeEventListener('hashchange', callback)
}

export const useRoute = () =>
  useSyncExternalStore(subscribe, () => window.location.hash.replace(/^#/, '') || '/')
