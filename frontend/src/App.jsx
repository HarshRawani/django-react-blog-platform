import { useState, useEffect } from 'react'

function App() {
  const [message, setMessage] = useState('Loading...')

  useEffect(() => {
    fetch(`http://127.0.0.1:8000/api/health/`)
      .then((response) => response.json())
      .then((data) => setMessage(data.status))
      .catch(() => setMessage('Could not reach the backend'))
  }, [])

  return <h1>Backend says: {message}</h1>
}

export default App