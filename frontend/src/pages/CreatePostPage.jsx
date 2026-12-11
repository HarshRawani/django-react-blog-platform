import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { getFieldErrors } from '../api/formErrors.js'
import FormField from '../components/FormField.jsx'

const MAX_IMAGE_SIZE = 2 * 1024 * 1024 // 2 MB, the same limit as the backend
const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']

function CreatePostPage() {
  const navigate = useNavigate()
  const [title, setTitle] = useState('')
  const [content, setContent] = useState('')
  const [categoryId, setCategoryId] = useState('')
  const [image, setImage] = useState(null)
  const [categories, setCategories] = useState([])
  const [categoriesFailed, setCategoriesFailed] = useState(false)
  const [fieldErrors, setFieldErrors] = useState({})
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    let cancelled = false

    api
      .get('/api/categories/', { auth: false })
      .then((data) => {
        if (!cancelled) {
          setCategories(data)
        }
      })
      .catch(() => {
        if (!cancelled) {
          setCategoriesFailed(true)
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  async function handleSubmit(event) {
    event.preventDefault()
    setFormError('')

    // Quick checks in the browser.
    const errors = {}
    if (!title.trim()) {
      errors.title = 'Please enter a title.'
    }
    if (!content.trim()) {
      errors.content = 'Please write some content.'
    }
    if (image) {
      if (!ALLOWED_IMAGE_TYPES.includes(image.type)) {
        errors.image = 'Only JPEG, PNG and WebP images are allowed.'
      } else if (image.size > MAX_IMAGE_SIZE) {
        errors.image = 'Image must be 2 MB or smaller.'
      }
    }
    setFieldErrors(errors)
    if (Object.keys(errors).length > 0) {
      return
    }

    const formData = new FormData()
    formData.append('title', title.trim())
    formData.append('content', content.trim())
    if (categoryId) {
      formData.append('category', categoryId)
    }
    if (image) {
      formData.append('image', image)
    }

    setSubmitting(true)
    try {
      const post = await api.post('/api/posts/', formData)
      navigate(`/posts/${post.id}`)
    } catch (err) {
      const serverErrors = getFieldErrors(err)
      if (Object.keys(serverErrors).length > 0) {
        setFieldErrors(serverErrors)
      } else if (err instanceof ApiError && err.status === 401) {
        setFormError('Your session has expired. Please log in again.')
      } else if (err instanceof ApiError) {
        setFormError('Something went wrong. Please try again.')
      } else {
        setFormError('Could not reach the server. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="card">
      <h1>Create a post</h1>

      {formError && (
        <p className="error-message" role="alert">
          {formError}
        </p>
      )}

      <form onSubmit={handleSubmit}>
        <FormField
          id="title"
          label="Title"
          type="text"
          maxLength={200}
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          error={fieldErrors.title}
        />

        <FormField
          id="content"
          label="Content"
          multiline
          rows={10}
          value={content}
          onChange={(event) => setContent(event.target.value)}
          error={fieldErrors.content}
        />

        <div className="form-field">
          <label htmlFor="category">Category (optional)</label>
          <select
            id="category"
            value={categoryId}
            onChange={(event) => setCategoryId(event.target.value)}
          >
            <option value="">No category</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
          {categoriesFailed && (
            <p className="form-hint">
              Categories could not be loaded. You can still publish without one.
            </p>
          )}
          {fieldErrors.category && (
            <p className="field-error" role="alert">
              {fieldErrors.category}
            </p>
          )}
        </div>

        <FormField
          id="image"
          label="Image (optional)"
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hint="JPEG, PNG or WebP, up to 2 MB."
          onChange={(event) => setImage(event.target.files[0] || null)}
          error={fieldErrors.image}
        />

        <div className="form-actions">
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? 'Publishing...' : 'Publish'}
          </button>
          <Link to="/" className="btn btn-secondary">
            Cancel
          </Link>
        </div>
      </form>
    </div>
  )
}

export default CreatePostPage