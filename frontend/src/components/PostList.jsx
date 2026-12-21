import { useEffect, useState } from 'react'
import { api } from '../api/client.js'
import EmptyState from './EmptyState.jsx'
import ErrorMessage from './ErrorMessage.jsx'
import Loading from './Loading.jsx'
import PostCard from './PostCard.jsx'

// Shows the first page of posts from one API address.
// Where it is used with a changing address, give it key={path}
// so the list starts fresh when the address changes.
function PostList({ path, emptyTitle, emptyMessage }) {
  const [posts, setPosts] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [failed, setFailed] = useState(false)
  // Adding 1 to this makes the effect below run again ("Try again").
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let cancelled = false

    api
      .get(path)
      .then((data) => {
        if (!cancelled) {
          setPosts(data.results)
          setTotal(data.count)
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
  }, [path, attempt])

  function handleRetry() {
    setFailed(false)
    setLoading(true)
    setAttempt((current) => current + 1)
  }

  return (
    <>
      {loading && <Loading label="Loading posts..." />}

      {failed && (
        <ErrorMessage
          message="Could not load posts. Check your connection and try again."
          onRetry={handleRetry}
        />
      )}

      {!loading && !failed && posts.length === 0 && (
        <EmptyState title={emptyTitle}>{emptyMessage}</EmptyState>
      )}

      {!loading && !failed && total > posts.length && (
        <p className="page-note">
          Showing the newest {posts.length} of {total} posts.
        </p>
      )}

      {posts.map((post) => (
        <PostCard key={post.id} post={post} />
      ))}
    </>
  )
}

export default PostList