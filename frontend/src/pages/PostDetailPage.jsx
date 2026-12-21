import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client.js'
import CommentsSection from '../components/CommentsSection.jsx'
import ErrorMessage from '../components/ErrorMessage.jsx'
import LikeButton from '../components/LikeButton.jsx'
import Loading from '../components/Loading.jsx'
import NotFoundMessage from '../components/NotFoundMessage.jsx'
import PostMeta from '../components/PostMeta.jsx'
import { useAuth } from '../context/authContext.js'
import { useApiGet } from '../hooks/useApiGet.js'

function PostDetailPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const {
    data: post,
    loading,
    notFound,
    failed,
    retry,
  } = useApiGet(`/api/posts/${id}/`)
  const [deleting, setDeleting] = useState(false)
  const [deleteError, setDeleteError] = useState('')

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

  if (loading) {
    return <Loading label="Loading post..." />
  }

  if (notFound) {
    return (
      <NotFoundMessage title="Post not found">
        This post does not exist, or it was deleted.
      </NotFoundMessage>
    )
  }

  if (failed) {
    return (
      <ErrorMessage
        message="Could not load this post. Check your connection and try again."
        onRetry={retry}
      />
    )
  }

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