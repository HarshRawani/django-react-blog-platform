import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client.js'
import ErrorMessage from '../components/ErrorMessage.jsx'
import Loading from '../components/Loading.jsx'
import NotFoundMessage from '../components/NotFoundMessage.jsx'
import PostForm from '../components/PostForm.jsx'
import { useAuth } from '../context/authContext.js'
import { useApiGet } from '../hooks/useApiGet.js'
import { useToast } from '../context/toastContext.js'

function EditPostPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const { showToast } = useToast()
  const {
    data: post,
    loading,
    notFound,
    failed,
    retry,
  } = useApiGet(`/api/posts/${id}/`)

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

  // Only a convenience. The server refuses edits from anyone else anyway.
  if (post.author_id !== user.id) {
    return (
      <>
        <h1>Not allowed</h1>
        <p>
          You can only edit your own posts.{' '}
          <Link to={`/posts/${post.id}`}>Back to the post</Link>
        </p>
      </>
    )
  }

  async function handleSave(formData) {
    await api.patch(`/api/posts/${post.id}/`, formData)
    showToast('Post updated.')
    navigate(`/posts/${post.id}`)
  }

  return (
    <div className="card">
      <h1>Edit post</h1>
      <PostForm
        key={post.id}
        post={post}
        submitLabel="Save changes"
        busyLabel="Saving..."
        cancelTo={`/posts/${post.id}`}
        onSave={handleSave}
      />
    </div>
  )
}

export default EditPostPage