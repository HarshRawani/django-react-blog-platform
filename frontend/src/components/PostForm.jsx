import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ApiError, api } from '../api/client.js'
import { getFieldErrors } from '../api/formErrors.js'
import { useFieldErrors } from '../hooks/useFieldErrors.js'
import { focusFirstError } from '../utils/validation.js'
import FormField from './FormField.jsx'

const MAX_IMAGE_SIZE = 2 * 1024 * 1024 // 2 MB, the same limit as the backend
const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const TITLE_MAX = 200 // the same limit as the backend

// The form's fields in screen order: [errorKey, elementId]
const FIELDS = [
  ['title', 'title'],
  ['content', 'content'],
  ['category', 'category'],
  ['image', 'image'],
]

// Used by the create page and the edit page.
// `post` is given only when editing. `onSave(formData)` sends the request.
function PostForm({ post, submitLabel, busyLabel, cancelTo, onSave }) {
  const [title, setTitle] = useState(post ? post.title : '')
  const [content, setContent] = useState(post ? post.content : '')
  const [categoryId, setCategoryId] = useState(
    post && post.category ? String(post.category) : '',
  )
  const [image, setImage] = useState(null)
  const [removeImage, setRemoveImage] = useState(false)
  const [categories, setCategories] = useState([])
  const [categoriesFailed, setCategoriesFailed] = useState(false)
  const { fieldErrors, setFieldErrors, clearError } = useFieldErrors()
  const [formError, setFormError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const hasCurrentImage = Boolean(post && post.image)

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

    // Quick checks in the browser. The server checks everything again.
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
      focusFirstError(errors, FIELDS)
      return
    }

    const formData = new FormData()
    formData.append('title', title.trim())
    formData.append('content', content.trim())
    formData.append('category', categoryId) // '' means "no category"
    if (image) {
      formData.append('image', image)
    } else if (removeImage) {
      formData.append('image', '') // '' means "no image"
    }

    setSubmitting(true)
    try {
      await onSave(formData)
    } catch (err) {
      const serverErrors = getFieldErrors(err)
      if (Object.keys(serverErrors).length > 0) {
        setFieldErrors(serverErrors)
        focusFirstError(serverErrors, FIELDS)
      } else if (err instanceof ApiError && err.status === 401) {
        setFormError('Your session has expired. Please log in again.')
      } else if (err instanceof ApiError && err.status === 403) {
        setFormError('You are not allowed to change this post.')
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
    <>
      {formError && (
        <p className="error-message" role="alert">
          {formError}
        </p>
      )}

      <form onSubmit={handleSubmit} noValidate>
        <FormField
          id="title"
          label="Title"
          type="text"
          maxLength={TITLE_MAX}
          hint={`${title.length} / ${TITLE_MAX} characters`}
          value={title}
          onChange={(event) => {
            setTitle(event.target.value)
            clearError('title')
          }}
          error={fieldErrors.title}
        />

        <FormField
          id="content"
          label="Content"
          multiline
          rows={10}
          value={content}
          onChange={(event) => {
            setContent(event.target.value)
            clearError('content')
          }}
          error={fieldErrors.content}
        />

        <div className="form-field">
          <label htmlFor="category">Category (optional)</label>
          <select
            id="category"
            value={categoryId}
            onChange={(event) => {
              setCategoryId(event.target.value)
              clearError('category')
            }}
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
              Categories could not be loaded. You can still save without one.
            </p>
          )}
          {fieldErrors.category && (
            <p className="field-error" role="alert">
              {fieldErrors.category}
            </p>
          )}
        </div>

        {hasCurrentImage && (
          <div className="current-image">
            <p className="form-label">Current image</p>
            <img className="form-image-preview" src={post.image} alt="" />
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={removeImage}
                onChange={(event) => setRemoveImage(event.target.checked)}
              />
              Remove this image
            </label>
          </div>
        )}

        <FormField
          id="image"
          label={hasCurrentImage ? 'Replace image (optional)' : 'Image (optional)'}
          type="file"
          accept="image/jpeg,image/png,image/webp"
          hint="JPEG, PNG or WebP, up to 2 MB."
          onChange={(event) => {
            setImage(event.target.files[0] || null)
            clearError('image')
          }}
          error={fieldErrors.image}
        />

        <div className="form-actions">
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? busyLabel : submitLabel}
          </button>
          <Link to={cancelTo} className="btn btn-secondary">
            Cancel
          </Link>
        </div>
      </form>
    </>
  )
}

export default PostForm