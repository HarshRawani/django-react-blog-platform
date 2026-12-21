import { Link } from 'react-router-dom'

function NotFoundMessage({ code, title, children }) {
  return (
    <div className="not-found">
      {code && <p className="not-found-code">{code}</p>}
      <h1>{title}</h1>
      <p>{children}</p>
      <Link to="/" className="btn">
        Go home
      </Link>
    </div>
  )
}

export default NotFoundMessage