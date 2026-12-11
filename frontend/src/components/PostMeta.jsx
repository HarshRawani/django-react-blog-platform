import { formatDate } from '../utils/format.js'

function PostMeta({ post }) {
  return (
    <p className="post-meta">
      <span>by {post.author}</span>
      <span>{formatDate(post.created_at)}</span>
      {post.category_name && <span className="badge">{post.category_name}</span>}
    </p>
  )
}

export default PostMeta