import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { useAuth } from '../context/authContext.js'

function FollowButton({ username, following, onChange }) {
  const { isAuthenticated } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // A logged-out visitor is never shown as following anyone.
  const showFollowing = isAuthenticated && following

  async function handleClick() {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: location } })
      return
    }

    setBusy(true)
    setError('')
    try {
      const path = `/api/users/${encodeURIComponent(username)}/follow/`
      const data = showFollowing ? await api.delete(path) : await api.post(path)
      onChange(data)
    } catch (err) {
      if (err instanceof ApiError && err.status === 400) {
        setError(err.message)
      } else if (err instanceof ApiError && err.status === 401) {
        setError('Please log in again.')
      } else {
        setError('Could not update. Please try again.')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <button
        type="button"
        className={showFollowing ? 'btn btn-secondary' : 'btn'}
        onClick={handleClick}
        disabled={busy}
        aria-pressed={showFollowing}
      >
        {busy ? 'Please wait...' : showFollowing ? 'Unfollow' : 'Follow'}
      </button>
      {error && (
        <p className="field-error" role="alert">
          {error}
        </p>
      )}
    </>
  )
}

export default FollowButton