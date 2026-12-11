import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import CommentsSection from '../components/CommentsSection.jsx'
import LikeButton from '../components/LikeButton.jsx'
import PostMeta from '../components/PostMeta.jsx'
import { useAuth } from '../context/authContext.js'

function PostDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  // We remember which post id the answer belongs to.
  const [result, setResult] = useState({ id: null, post: null, problem: null })
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')

  useEffect(() => {
    let cancelled = false

    api
      .get(`/api/posts/${id}/`)
      .then((post) => {
        if (!cancelled) {
          setResult({ id, post, problem: null })
        }
      })
      .catch((err) => {
        if (!cancelled) {
          const notFound = err instanceof ApiError && err.status === 404
          setResult({ id, post: null, problem: notFound ? 'notfound' : 'error' })
        }
      })

    return () => {
      cancelled = true
    }
  }, [id])

  async function handleDelete() {
    if (
      !window.confirm(
        'Delete this post? Its comments and likes will be deleted too.',
      )
    ) {
      return
    }
    setDeleting(true)
    setDeleteError('')
    try {
      await api.delete(`/api/posts/${id}/`)
      navigate('/')
    } catch {
      setDeleteError('Could not delete the post. Please try again.')
      setDeleting(false)
    }
  }

  // The stored answer is for a different post, so we are still loading.
  if (result.id !== id) {
    return <p>Loading...</p>
  }

  if (result.problem === 'notfound') {
    return (
      <>
        <h1>Post not found</h1>
        <p>
          This post does not exist, or it was deleted. <Link to="/">Go home</Link>
        </p>
      </>
    )
  }

  if (result.problem === 'error') {
    return (
      <p className="error-message" role="alert">
        Could not load this post. Please try again.
      </p>
    )
  }

  const { post } = result
  const isAuthor = user && user.id === post.author_id

  return (
    <>
      <article className="card">
        <Link to="/" className="back-link">
          ← Back to all posts
        </Link>
        <h1>{post.title}</h1>
        <PostMeta post={post} />
        {post.image && (
          <img className="post-image" src={post.image} alt={post.title} />
        )}
        <p className="post-content">{post.content}</p>
        <div className="post-actions">
          <LikeButton
            key={post.id}
            postId={post.id}
            initialLiked={post.is_liked}
            initialCount={post.likes_count}
          />
        </div>

        {isAuthor && (
          <div className="post-owner-actions">
            <Link to={`/posts/${post.id}/edit`} className="btn btn-secondary">
              Edit
            </Link>
            <button
              type="button"
              className="btn btn-danger"
              onClick={handleDelete}
              disabled={deleting}
            >
              {deleting ? 'Deleting...' : 'Delete'}
            </button>
          </div>
        )}

        {deleteError && (
          <p className="error-message" role="alert">
            {deleteError}
          </p>
        )}
      </article>

      <CommentsSection key={post.id} postId={post.id} />
    </>
  )
}

export default PostDetailPage