import { useSearchParams } from 'react-router-dom'
import { useApiGet } from '../hooks/useApiGet.js'
import EmptyState from './EmptyState.jsx'
import ErrorMessage from './ErrorMessage.jsx'
import Loading from './Loading.jsx'
import Pagination from './Pagination.jsx'
import PostCard from './PostCard.jsx'

const PAGE_SIZE = 10 // must match PAGE_SIZE in the backend settings

// The address is typed by people, so anything odd means page 1.
function readPage(searchParams) {
  const value = Number(searchParams.get('page'))
  return Number.isInteger(value) && value >= 1 ? value : 1
}

function withPage(path, page) {
  if (page === 1) {
    return path
  }
  return `${path}${path.includes('?') ? '&' : '?'}page=${page}`
}

// Shows one page of posts from one API address, with Previous / Next buttons.
function PostList({ path, emptyTitle, emptyMessage }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = readPage(searchParams)
  const { data, loading, notFound, failed, retry } = useApiGet(
    withPage(path, page),
  )

  function goToPage(newPage) {
    // This replaces all parameters. Fine for now: page is the only one.
    setSearchParams(newPage === 1 ? {} : { page: String(newPage) })
    window.scrollTo({ top: 0 })
  }

  if (loading) {
    return <Loading label="Loading posts..." />
  }

  // A page number past the last page makes Django answer 404.
  if (notFound && page > 1) {
    return (
      <EmptyState title="This page does not exist">
        There are no posts this far back.{' '}
        <button
          type="button"
          className="link-button"
          onClick={() => goToPage(1)}
        >
          Go to the first page
        </button>
      </EmptyState>
    )
  }

  if (notFound || failed) {
    return (
      <ErrorMessage
        message="Could not load posts. Check your connection and try again."
        onRetry={retry}
      />
    )
  }

  const posts = data.results
  const totalPages = Math.max(1, Math.ceil(data.count / PAGE_SIZE))

  if (posts.length === 0) {
    return <EmptyState title={emptyTitle}>{emptyMessage}</EmptyState>
  }

  return (
    <>
      {posts.map((post) => (
        <PostCard key={post.id} post={post} />
      ))}
      <Pagination page={page} totalPages={totalPages} onPageChange={goToPage} />
    </>
  )
}

export default PostList