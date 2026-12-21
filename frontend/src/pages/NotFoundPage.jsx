import NotFoundMessage from '../components/NotFoundMessage.jsx'

function NotFoundPage() {
  return (
    <NotFoundMessage code="404" title="Page not found">
      The page you are looking for does not exist or may have been moved.
    </NotFoundMessage>
  )
}

export default NotFoundPage