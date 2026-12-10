import { Navigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/authContext.js'

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()

  // We don't know yet whether the saved session is valid, so we wait.
  if (loading) {
    return <p>Loading...</p>
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return children
}

export default ProtectedRoute