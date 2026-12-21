import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { ApiError } from '../api/client.js'
import { useAuth } from '../context/authContext.js'
import Loading from '../components/Loading.jsx'
import { useToast } from '../context/toastContext.js'

function LoginPage() {
  const { isAuthenticated, loading, login } = useAuth()
  const location = useLocation()
  const { showToast } = useToast()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  // Where to go after logging in: the page the user wanted, or Home.
  const redirectTo = location.state?.from?.pathname || '/'

  if (loading) {
    return <Loading />
  }
  // Already logged in (or just logged in): leave the login page.
  if (isAuthenticated) {
    return <Navigate to={redirectTo} replace />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const me = await login(username.trim(), password)
      showToast(`Welcome back, ${me.username}!`)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError('Incorrect username or password.')
      } else if (err instanceof ApiError && err.status === 400) {
        setError('Please enter your username and password.')
      } else {
        setError('Could not reach the server. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card auth-card">
      <h1>Log in</h1>

      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      <form onSubmit={handleSubmit}>
        <div className="form-field">
          <label htmlFor="username">Username</label>
          <input
            id="username"
            type="text"
            autoComplete="username"
            value={username}
            onChange={(event) => setUsername(event.target.value)}
            required
          />
        </div>

        <div className="form-field">
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </div>

        <button type="submit" className="btn btn-block" disabled={submitting}>
          {submitting ? 'Logging in...' : 'Log in'}
        </button>
      </form>

      <p className="form-footer">
        No account yet? <Link to="/register">Register</Link>
      </p>
    </div>
  )
}

export default LoginPage