import { useEffect, useState } from 'react'
import { api } from '../api/client.js'
import PostCard from './PostCard.jsx'

// Shows the first page of posts from one API address.
// Where it is used with a changing address, give it key={path}
// so the list starts fresh when the address changes.
function PostList({ path, emptyMessage }) {
  const [posts, setPosts] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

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
          setError('Could not load posts. Please try again.')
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
  }, [path])

  return (
    <>
      {loading && <p>Loading...</p>}

      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {!loading && !error && posts.length === 0 && <p>{emptyMessage}</p>}

      {!loading && !error && total > posts.length && (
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