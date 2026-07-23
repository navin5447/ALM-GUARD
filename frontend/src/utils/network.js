const normalizeBaseUrl = (value) => {
  if (!value) {
    return ''
  }

  return value.trim().replace(/\/$/, '')
}

const apiBaseUrl = normalizeBaseUrl(import.meta.env.VITE_API_URL)
const wsBaseUrl = normalizeBaseUrl(import.meta.env.VITE_WS_URL)

export const apiUrl = (path) => {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`
  return apiBaseUrl ? `${apiBaseUrl}${normalizedPath}` : normalizedPath
}

export const wsUrl = (path) => {
  const normalizedPath = path.startsWith('/') ? path : `/${path}`

  if (wsBaseUrl) {
    return `${wsBaseUrl}${normalizedPath}`
  }

  if (apiBaseUrl) {
    const apiUrlObject = new URL(apiBaseUrl)
    const protocol = apiUrlObject.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${apiUrlObject.host}${normalizedPath}`
  }

  if (typeof window !== 'undefined') {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    return `${protocol}//${window.location.host}${normalizedPath}`
  }

  return normalizedPath
}