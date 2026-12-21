import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { getFieldErrors } from '../api/formErrors.js'
import FormField from '../components/FormField.jsx'
import { useAuth } from '../context/authContext.js'
import Loading from '../components/Loading.jsx'
import { useToast } from '../context/toastContext.js'

function RegisterPage() {
  const { isAuthenticated, loading, login } = useAuth()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [fieldErrors, setFieldErrors] = useState({})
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
    setFieldErrors({})

    if (password !== confirmPassword) {
      setFieldErrors({ confirmPassword: 'Passwords do not match.' })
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
      const errors = getFieldErrors(err)
      if (Object.keys(errors).length > 0) {
        setFieldErrors(errors)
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

      <form onSubmit={handleSubmit}>
        <FormField
          id="username"
          label="Username"
          type="text"
          autoComplete="username"
          value={username}
          onChange={(event) => setUsername(event.target.value)}
          error={fieldErrors.username}
          required
        />
        <FormField
          id="email"
          label="Email"
          type="email"
          autoComplete="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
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
          onChange={(event) => setPassword(event.target.value)}
          error={fieldErrors.password}
          required
        />
        <FormField
          id="confirm-password"
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          value={confirmPassword}
          onChange={(event) => setConfirmPassword(event.target.value)}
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