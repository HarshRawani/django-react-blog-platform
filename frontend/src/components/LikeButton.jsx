import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { useAuth } from '../context/authContext.js'
import { useToast } from '../context/toastContext.js'
import { pluralize } from '../utils/format.js'
import './LikeButton.css'

function LikeButton({ postId, initialLiked, initialCount }) {
  const { isAuthenticated } = useAuth()
  const { showToast } = useToast()
  const navigate = useNavigate()
  const location = useLocation()
  const [liked, setLiked] = useState(initialLiked)
  const [count, setCount] = useState(initialCount)
  const [busy, setBusy] = useState(false)

  // A logged-out visitor never sees a filled heart.
  const showLiked = isAuthenticated && liked

  async function handleClick() {
    if (!isAuthenticated) {
      navigate('/login', { state: { from: location } })
      return
    }

    setBusy(true)
    try {
      const data = showLiked
        ? await api.delete(`/api/posts/${postId}/like/`)
        : await api.post(`/api/posts/${postId}/like/`)
      setLiked(data.liked)
      setCount(data.likes_count)
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        showToast('Please log in again.', 'error')
      } else {
        showToast('Could not update your like. Please try again.', 'error')
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <button
      type="button"
      className={showLiked ? 'like-button liked' : 'like-button'}
      onClick={handleClick}
      disabled={busy}
      aria-pressed={showLiked}
    >
      <span aria-hidden="true">{showLiked ? '♥' : '♡'}</span>
      {pluralize(count, 'like')}
    </button>
  )
}

export default LikeButton