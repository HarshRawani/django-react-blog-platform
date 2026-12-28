import {
  clearTokens,
  getAccessToken,
  getRefreshToken,
  saveTokens,
} from './tokens.js'

// The backend address, without a trailing slash (a slash would give "//api/...").
const BASE_URL = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

if (!BASE_URL) {
  console.error('VITE_API_URL is not set, so the app cannot reach the API.')
}

// An error that keeps the HTTP status and the data Django sent back,
// so forms can show field errors such as "username already exists".
export class ApiError extends Error {
  constructor(status, data) {
    super(getErrorMessage(status, data))
    this.name = 'ApiError'
    this.status = status
    this.data = data
  }
}

function getErrorMessage(status, data) {
  if (data && typeof data.detail === 'string') {
    return data.detail
  }
  return `Request failed (status ${status})`
}

// The Authentication Context registers a function here, so the helper can
// tell the app when the session has expired for good.
let onAuthFailure = null

export function setAuthFailureHandler(handler) {
  onAuthFailure = handler
}

// If several requests fail at once, they share one refresh call.
let refreshPromise = null

function refreshAccessToken() {
  const refresh = getRefreshToken()
  if (!refresh) {
    return Promise.resolve(false)
  }
  if (!refreshPromise) {
    refreshPromise = fetch(`${BASE_URL}/api/auth/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh }),
    })
      .then(async (response) => {
        if (response.status === 401) {
          return false // the refresh token is expired or blacklisted
        }
        if (!response.ok) {
          throw new Error('Could not refresh the session.')
        }
        const data = await response.json()
        saveTokens({ access: data.access })
        return true
      })
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

function send(path, { method, body, withToken }) {
  const headers = {}
  let payload

  if (body instanceof FormData) {
    payload = body // the browser sets the Content-Type for uploads
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  if (withToken) {
    const token = getAccessToken()
    if (token) {
      headers.Authorization = `Bearer ${token}`
    }
  }

  return fetch(`${BASE_URL}${path}`, { method, headers, body: payload })
}

export async function apiRequest(
  path,
  { method = 'GET', body, auth = true } = {},
) {
  let response = await send(path, { method, body, withToken: auth })

  if (response.status === 401 && auth && getRefreshToken()) {
    const refreshed = await refreshAccessToken()
    if (refreshed) {
      response = await send(path, { method, body, withToken: true })
    } else {
      clearTokens()
      if (onAuthFailure) {
        onAuthFailure()
      }
      response = await send(path, { method, body, withToken: false })
    }
  }

  let data = null
  if (response.status !== 204) {
    try {
      data = await response.json()
    } catch {
      data = null
    }
  }

  if (!response.ok) {
    throw new ApiError(response.status, data)
  }
  return data
}

// Short helpers, so pages can write api.get('/api/posts/')
export const api = {
  get: (path, options) => apiRequest(path, { ...options, method: 'GET' }),
  post: (path, body, options) =>
    apiRequest(path, { ...options, method: 'POST', body }),
  put: (path, body, options) =>
    apiRequest(path, { ...options, method: 'PUT', body }),
  patch: (path, body, options) =>
    apiRequest(path, { ...options, method: 'PATCH', body }),
  delete: (path, options) => apiRequest(path, { ...options, method: 'DELETE' }),
}