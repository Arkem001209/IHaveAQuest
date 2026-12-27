/** Small things kept on this phone, so the app can open without a signal. */

const PREFIX = 'quest:'

export function load<T>(key: string): T | null {
  try {
    const value = localStorage.getItem(PREFIX + key)
    return value === null ? null : (JSON.parse(value) as T)
  } catch {
    return null
  }
}

export function save(key: string, value: unknown): void {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify(value))
  } catch {
    // Storage can be full or switched off. The app works without it.
  }
}

export function forgetEverything(): void {
  try {
    for (const key of Object.keys(localStorage)) {
      if (key.startsWith(PREFIX)) localStorage.removeItem(key)
    }
  } catch {
    // Nothing was stored.
  }
}
