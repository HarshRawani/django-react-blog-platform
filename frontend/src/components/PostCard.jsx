import { Link } from 'react-router-dom'
import { pluralize } from '../utils/format.js'
import PostMeta from './PostMeta.jsx'
import './PostCard.css'
import LikeButton from './LikeButton.jsx'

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
      <div className="post-actions">
        <LikeButton
          postId={post.id}
          initialLiked={post.is_liked}
          initialCount={post.likes_count}
        />
        <span className="post-stats">
          {pluralize(post.comments_count, 'comment')}
        </span>
      </div>
    </article>
  )
}

export default PostCard