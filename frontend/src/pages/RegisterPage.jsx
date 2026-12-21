import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { getFieldErrors } from '../api/formErrors.js'
import FormField from '../components/FormField.jsx'
import Loading from '../components/Loading.jsx'
import { useAuth } from '../context/authContext.js'
import { useToast } from '../context/toastContext.js'
import { useFieldErrors } from '../hooks/useFieldErrors.js'
import {
  focusFirstError,
  validateEmail,
  validatePassword,
  validateUsername,
} from '../utils/validation.js'

// The form's fields in screen order: [errorKey, elementId]
const FIELDS = [
  ['username', 'username'],
  ['email', 'email'],
  ['password', 'password'],
  ['confirmPassword', 'confirm-password'],
]

function RegisterPage() {
  const { isAuthenticated, loading, login } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const { fieldErrors, setFieldErrors, clearError } = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  if (loading) {
    return <Loading />
  }

  // Logged in already (or just registered and logged in): go home.
  if (isAuthenticated) {
    return <Navigate to="/" replace />
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')

    // Quick checks in the browser. The server checks everything again.
    const errors = {}
    const usernameError = validateUsername(username)
    if (usernameError) {
      errors.username = usernameError
    }
    const emailError = validateEmail(email)
    if (emailError) {
      errors.email = emailError
    }
    const passwordError = validatePassword(password)
    if (passwordError) {
      errors.password = passwordError
    }
    if (!confirmPassword) {
      errors.confirmPassword = 'Please confirm your password.'
    } else if (password !== confirmPassword) {
      errors.confirmPassword = 'Passwords do not match.'
    }
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) {
      focusFirstError(errors, FIELDS)
      return
    }

    setSubmitting(true)
    try {
      const cleanUsername = username.trim()
      await api.post(
        '/api/auth/register/',
        { username: cleanUsername, email: email.trim(), password },
        { auth: false },
      )
      try {
        await login(cleanUsername, password)
        showToast(`Welcome, ${cleanUsername}! Your account has been created.`)
      } catch {
        // The account exists, but the automatic login failed.
        showToast('Your account was created. Please log in.')
        navigate('/login', { replace: true })
      }
    } catch (err) {
      const serverErrors = getFieldErrors(err)
      if (Object.keys(serverErrors).length > 0) {
        setFieldErrors(serverErrors)
        focusFirstError(serverErrors, FIELDS)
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
      <h1>Create an account</h1>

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
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value)
            clearError('email')
          }}
          error={fieldErrors.email}
          required
        />
        <FormField
          id="password"
          label="Password"
          type="password"
          autoComplete="new-password"
          hint="At least 8 characters. Avoid common passwords and all-number passwords."
          value={password}
          onChange={(event) => {
            setPassword(event.target.value)
            clearError('password')
            clearError('confirmPassword')
          }}
          error={fieldErrors.password}
          required
        />
        <FormField
          id="confirm-password"
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(event) => {
            setConfirmPassword(event.target.value)
            clearError('confirmPassword')
          }}
          error={fieldErrors.confirmPassword}
          required
        />

        <button type="submit" className="btn btn-block" disabled={submitting}>
          {submitting ? 'Creating account...' : 'Register'}
        </button>
      </form>

      <p className="form-footer">
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </div>
  )
}

export default RegisterPage