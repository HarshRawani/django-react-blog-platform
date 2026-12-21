import { Link } from 'react-router-dom'
import PostList from '../components/PostList.jsx'

function HomePage() {
  return (
    <>
      <h1>Latest posts</h1>
      <PostList
        path="/api/posts/"
        emptyTitle="No posts yet"
        emptyMessage={
          <>
            Be the first to <Link to="/posts/new">write one</Link>.
          </>
        }
      />
    </>
  )
}

export default HomePage