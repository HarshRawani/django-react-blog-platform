import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router-dom'
import { ApiError } from '../api/client.js'
import FormField from '../components/FormField.jsx'
import Loading from '../components/Loading.jsx'
import { useAuth } from '../context/authContext.js'
import { useToast } from '../context/toastContext.js'
import { useFieldErrors } from '../hooks/useFieldErrors.js'
import { focusFirstError } from '../utils/validation.js'

// The form's fields in screen order: [errorKey, elementId]
const FIELDS = [
  ['username', 'username'],
  ['password', 'password'],
]

function LoginPage() {
  const { isAuthenticated, loading, login } = useAuth()
  const { showToast } = useToast()
  const location = useLocation()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const { fieldErrors, setFieldErrors, clearError } = useFieldErrors()
  const [formError, setFormError] = useState('')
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
    setFormError('')

    // We only check that both fields are filled in. We never judge the
    // password's strength here: an older, shorter password must still work.
    const errors = {}
    if (!username.trim()) {
      errors.username = 'Please enter your username.'
    }
    if (!password) {
      errors.password = 'Please enter your password.'
    }
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) {
      focusFirstError(errors, FIELDS)
      return
    }

    setSubmitting(true)
    try {
      const me = await login(username.trim(), password)
      showToast(`Welcome back, ${me.username}!`)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setFormError('Incorrect username or password.')
      } else if (err instanceof ApiError) {
        setFormError('Something went wrong. Please try again.')
      } else {
        setFormError('Could not reach the server. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card auth-card">
      <h1>Log in</h1>

      {formError && (
        <p className="error-message" role="alert">
          {formError}
        </p>
      )}

      <form onSubmit={handleSubmit} noValidate>
        <FormField
          id="username"
          label="Username"
          type="text"
          autoComplete="username"
          value={username}
          onChange={(event) => {
            setUsername(event.target.value)
            clearError('username')
          }}
          error={fieldErrors.username}
          required
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          autoComplete="current-password"
          value={password}
          onChange={(event) => {
            setPassword(event.target.value)
            clearError('password')
          }}
          error={fieldErrors.password}
          required
        />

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