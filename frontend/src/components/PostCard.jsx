import { Link } from 'react-router-dom'
import { pluralize } from '../utils/format.js'
import PostMeta from './PostMeta.jsx'
import './PostCard.css'

const EXCERPT_LENGTH = 200

function makeExcerpt(text) {
  if (text.length <= EXCERPT_LENGTH) {
    return text
  }
  return `${text.slice(0, EXCERPT_LENGTH).trimEnd()}...`
}

function PostCard({ post }) {
  return (
    <article className="card post-card">
      {post.image && (
        <img className="post-card-image" src={post.image} alt={post.title} />
      )}
      <h2 className="post-card-title">
        <Link to={`/posts/${post.id}`}>{post.title}</Link>
      </h2>
      <PostMeta post={post} />
      <p className="post-card-excerpt">{makeExcerpt(post.content)}</p>
      <p className="post-stats">
        {pluralize(post.likes_count, 'like')} ·{' '}
        {pluralize(post.comments_count, 'comment')}
      </p>
    </article>
  )
}

export default PostCard