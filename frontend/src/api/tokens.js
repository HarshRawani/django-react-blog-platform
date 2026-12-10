const ACCESS_KEY = 'access_token'
const REFRESH_KEY = 'refresh_token'

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY)
}

// Saves the tokens we are given. A refresh call returns only a new access
// token, so the refresh token is saved only when one is provided.
export function saveTokens({ access, refresh }) {
  if (access) {
    localStorage.setItem(ACCESS_KEY, access)
  }
  if (refresh) {
    localStorage.setItem(REFRESH_KEY, refresh)
  }
}

export function clearTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}