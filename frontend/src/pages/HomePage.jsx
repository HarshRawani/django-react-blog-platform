import { useEffect, useState } from 'react'
import { api } from '../api/client.js'
import PostCard from '../components/PostCard.jsx'

function HomePage() {
  const [posts, setPosts] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false

    api
      .get('/api/posts/')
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
  }, [])

  return (
    <>
      <h1>Latest posts</h1>

      {loading && <p>Loading...</p>}

      {error && (
        <p className="error-message" role="alert">
          {error}
        </p>
      )}

      {!loading && !error && posts.length === 0 && <p>No posts yet.</p>}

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

export default HomePage