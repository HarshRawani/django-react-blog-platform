import PostList from '../components/PostList.jsx'

function HomePage() {
  return (
    <>
      <h1>Latest posts</h1>
      <PostList path="/api/posts/" emptyMessage="No posts yet." />
    </>
  )
}

export default HomePage