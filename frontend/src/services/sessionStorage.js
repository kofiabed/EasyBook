/** Small local-storage adapter used by the frontend preview only. */
export function readSessionValue(key, fallback) {
  try {
    return JSON.parse(window.localStorage.getItem(key) || window.sessionStorage.getItem(key)) ?? fallback
  } catch {
    return fallback
  }
}

export function writeSessionValue(key, value) {
  window.localStorage.removeItem(key)
  window.sessionStorage.removeItem(key)
  if (value) (value.remember ? window.localStorage : window.sessionStorage).setItem(key, JSON.stringify(value))
}
