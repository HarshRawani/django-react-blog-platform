import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { useAuth } from '../context/authContext.js'
import { useToast } from '../context/toastContext.js'

function FollowButton({ username, following, onChange }) {
  const { isAuthenticated } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const location = useLocation()
  const [busy, setBusy] = useState(false)

  // A logged-out visitor is never shown as following anyone.
  const showFollowing = isAuthenticated && following

  async function handleClick() {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: location } })
      return
    }

    setBusy(true)
    try {
      const path = `/api/users/${encodeURIComponent(username)}/follow/`
      const data = showFollowing ? await api.delete(path) : await api.post(path)
      onChange(data)
    } catch (err) {
      if (err instanceof ApiError && err.status === 400) {
        showToast(err.message, 'error')
      } else if (err instanceof ApiError && err.status === 401) {
        showToast('Please log in again.', 'error')
      } else {
        showToast('Could not update. Please try again.', 'error')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      type="button"
      className={showFollowing ? 'btn btn-secondary' : 'btn'}
      onClick={handleClick}
      disabled={busy}
      aria-pressed={showFollowing}
    >
      {busy ? 'Please wait...' : showFollowing ? 'Unfollow' : 'Follow'}
    </button>
  )
}

export default FollowButton