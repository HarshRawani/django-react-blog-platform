import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import PostForm from '../components/PostForm.jsx'
import { useAuth } from '../context/authContext.js'

function EditPostPage() {
  const { id } = useParams()
  const { user } = useAuth()
  const navigate = useNavigate()
  const [result, setResult] = useState({ id: null, post: null, problem: null })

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