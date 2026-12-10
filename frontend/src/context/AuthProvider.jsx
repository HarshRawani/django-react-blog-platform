import { useCallback, useEffect, useState } from 'react'
import { api, setAuthFailureHandler } from '../api/client.js'
import {
  clearTokens,
  getRefreshToken,
  saveTokens,
} from '../api/tokens.js'
import { AuthContext } from './authContext.js'

function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // If we hold a saved session, we start in the "loading" state
  // until we know whose session it is.
  const [loading, setLoading] = useState(() => Boolean(getRefreshToken()))

  useEffect(() => {
    // Lets the API helper tell us when the session has expired for good.
    setAuthFailureHandler(() => setUser(null))

    if (!getRefreshToken()) {
      return
    }

    let cancelled = false
    api
      .get('/api/auth/me/')
      .then((data) => {
        if (!cancelled) {
          setUser(data)
        }
      })
      .catch(() => {
        // Not logged in. If the session was rejected, the helper
        // has already cleared the tokens.
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const login = useCallback(async (username, password) => {
    const tokens = await api.post(
      '/api/auth/login/',
      { username, password },
      { auth: false },
    )
    saveTokens(tokens)
    try {
      const me = await api.get('/api/auth/me/')
      setUser(me)
      return me
    } catch (error) {
      clearTokens()
      throw error
    }
  }, [])

  const logout = useCallback(async () => {
    const refresh = getRefreshToken()
    try {
      if (refresh) {
        await api.post('/api/auth/logout/', { refresh })
      }
    } catch {
      // Even if the server can't be reached, we still log out here.
    }
    clearTokens()
    setUser(null)
  }, [])

  const value = {
    user,
    loading,
    isAuthenticated: user !== null,
    login,
    logout,
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export default AuthProvider