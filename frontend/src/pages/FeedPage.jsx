import { Link } from 'react-router-dom'
import PostList from '../components/PostList.jsx'

function FeedPage() {
  return (
    <>
      <h1>Your feed</h1>
      <p className="page-note">Posts from the authors you follow.</p>
      <PostList
        path="/api/feed/"
        emptyTitle="Your feed is empty"
        emptyMessage={
          <>
            Follow some authors to see their posts here.{' '}
            <Link to="/">Browse all posts</Link>
          </>
        }
      />
    </>
  )
}

export default FeedPage