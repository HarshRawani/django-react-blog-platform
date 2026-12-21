import { useEffect, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { getFieldErrors } from '../api/formErrors.js'
import { useAuth } from '../context/authContext.js'
import { formatDate } from '../utils/format.js'
import FormField from './FormField.jsx'
import EmptyState from './EmptyState.jsx'
import ErrorMessage from './ErrorMessage.jsx'
import Loading from './Loading.jsx'
import './CommentsSection.css'

// Adds comments to a list without duplicates, oldest first (ids grow over time).
function mergeComments(current, incoming) {
  const byId = new Map()
  for (const comment of [...current, ...incoming]) {
    byId.set(comment.id, comment)
  }
  return [...byId.values()].sort((a, b) => a.id - b.id)
}

// Loads pages 1..upTo, stopping early if the list has no more pages.
async function fetchPages(postId, upTo) {
  let comments = []
  let total = 0
  let hasMore = true
  let loaded = 0
  for (let page = 1; page <= upTo && hasMore; page += 1) {
    const data = await api.get(`/api/posts/${postId}/comments/?page=${page}`)
    comments = comments.concat(data.results)
    total = data.count
    hasMore = data.next !== null
    loaded = page
  }
  return { comments, total, hasMore, loaded }
}

function CommentsSection({ postId }) {
  const { user, isAuthenticated } = useAuth()
  const location = useLocation()
  const [comments, setComments] = useState([])
  const [total, setTotal] = useState(0)
  const [pagesLoaded, setPagesLoaded] = useState(0)
  const [hasMore, setHasMore] = useState(false)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [failed, setFailed] = useState(false)
  // Adding 1 to this makes the loading effect run again ("Try again").
  const [attempt, setAttempt] = useState(0)
  const [actionError, setActionError] = useState('')
  const [text, setText] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  function applyResult(result) {
    setComments(result.comments)
    setTotal(result.total)
    setHasMore(result.hasMore)
    setPagesLoaded(result.loaded)
  }

  useEffect(() => {
    let cancelled = false

    fetchPages(postId, 1)
      .then((result) => {
        if (!cancelled) {
          setComments(result.comments)
          setTotal(result.total)
          setHasMore(result.hasMore)
          setPagesLoaded(result.loaded)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setFailed(true)
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false)
        }
      })

    return () => {
      cancelled = true
    }
  }, [postId, attempt])

  function handleRetry() {
    setFailed(false)
    setLoading(true)
    setAttempt((current) => current + 1)
  }

  async function handleLoadMore() {
    setActionError('')
    setLoadingMore(true)
    try {
      const nextPage = pagesLoaded + 1
      const data = await api.get(
        `/api/posts/${postId}/comments/?page=${nextPage}`,
      )
      setComments((current) => mergeComments(current, data.results))
      setTotal(data.count)
      setHasMore(data.next !== null)
      setPagesLoaded(nextPage)
    } catch {
      setActionError('Could not load more comments. Please try again.')
    } finally {
      setLoadingMore(false)
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setFieldError('')
    setActionError('')

    if (!text.trim()) {
      setFieldError('Please write a comment.')
      return
    }

    setSubmitting(true)
    try {
      const comment = await api.post(`/api/posts/${postId}/comments/`, {
        content: text.trim(),
      })
      setComments((current) => mergeComments(current, [comment]))
      setTotal((current) => current + 1)
      setText('')
    } catch (err) {
      const errors = getFieldErrors(err)
      if (errors.content) {
        setFieldError(errors.content)
      } else if (err instanceof ApiError && err.status === 401) {
        setActionError('Your session has expired. Please log in again.')
      } else {
        setActionError('Could not post your comment. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  async function handleDelete(commentId) {
    if (!window.confirm('Delete this comment?')) {
      return
    }
    setActionError('')
    try {
      await api.delete(`/api/comments/${commentId}/`)
    } catch {
      setActionError('Could not delete the comment. Please try again.')
      return
    }
    setComments((current) => current.filter((c) => c.id !== commentId))
    setTotal((current) => current - 1)

    // Pages can shift after a delete, so reload the ones we have shown.
    if (hasMore) {
      try {
        applyResult(await fetchPages(postId, Math.max(pagesLoaded, 1)))
      } catch {
        // Keep the list we already updated.
      }
    }
  }

  return (
    <section className="card comments">
      <h2>Comments ({total})</h2>

      {isAuthenticated ? (
        <form onSubmit={handleSubmit}>
          <FormField
            id="comment"
            label="Add a comment"
            multiline
            rows={3}
            value={text}
            onChange={(event) => setText(event.target.value)}
            error={fieldError}
          />
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? 'Posting...' : 'Post comment'}
          </button>
        </form>
      ) : (
        <p>
          <Link to="/login" state={{ from: location }}>
            Log in
          </Link>{' '}
          to leave a comment.
        </p>
      )}

      {actionError && (
        <p className="error-message" role="alert">
          {actionError}
        </p>
      )}

      {loading && <Loading label="Loading comments..." />}

      {failed && (
        <ErrorMessage
          message="Could not load comments. Check your connection and try again."
          onRetry={handleRetry}
        />
      )}

      {!loading && !failed && comments.length === 0 && (
        <EmptyState>No comments yet. Be the first to comment!</EmptyState>
      )}

      <ul className="comment-list">
        {comments.map((comment) => (
          <li key={comment.id} className="comment">
            <div className="comment-header">
              <Link
                to={`/users/${encodeURIComponent(comment.author)}`}
                className="comment-author"
              >
                {comment.author}
              </Link>
              <span>{formatDate(comment.created_at)}</span>
              {user && user.id === comment.author_id && (
                <button
                  type="button"
                  className="link-button danger"
                  onClick={() => handleDelete(comment.id)}
                >
                  Delete
                </button>
              )}
            </div>
            <p className="comment-content">{comment.content}</p>
          </li>
        ))}
      </ul>

      {hasMore && (
        <button
          type="button"
          className="btn btn-secondary"
          onClick={handleLoadMore}
          disabled={loadingMore}
        >
          {loadingMore ? 'Loading...' : 'Load more comments'}
        </button>
      )}
    </section>
  )
}

export default CommentsSection