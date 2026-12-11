import { useNavigate } from 'react-router-dom'
import { api } from '../api/client.js'
import PostForm from '../components/PostForm.jsx'

function CreatePostPage() {
  const navigate = useNavigate()

  async function handleSave(formData) {
    const post = await api.post('/api/posts/', formData)
    navigate(`/posts/${post.id}`)
  }

  return (
    <div className="card">
      <h1>Create a post</h1>
      <PostForm
        submitLabel="Publish"
        busyLabel="Publishing..."
        cancelTo="/"
        onSave={handleSave}
      />
    </div>
  )
}

export default CreatePostPage