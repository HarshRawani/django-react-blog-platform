import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/authContext.js'
import './Navbar.css'

function Navbar() {
  const { user, loading, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/')
  }

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="navbar-brand">
          Blog Platform
        </Link>
        <nav className="navbar-links">
          <NavLink to="/" end>
            Home
          </NavLink>
          {!loading && user && (
            <>
              <NavLink to="/posts/new">Create post</NavLink>
              <NavLink to="/feed">Feed</NavLink>
              <Link
                to={`/users/${encodeURIComponent(user.username)}`}
                className="navbar-user"
              >
                {user.username}
              </Link>
              <button
                type="button"
                className="navbar-button"
                onClick={handleLogout}
              >
                Logout
              </button>
            </>
          )}
          {!loading && !user && (
            <>
              <NavLink to="/login">Login</NavLink>
              <NavLink to="/register">Register</NavLink>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}

export default Navbar