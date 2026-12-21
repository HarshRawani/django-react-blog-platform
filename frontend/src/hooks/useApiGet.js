import { useCallback, useEffect, useState } from 'react'
import { ApiError, api } from '../api/client.js'

// Loads one address and tells the page what happened.
// Returns: data, loading, notFound, failed, retry, setData
export function useApiGet(path) {
  const [attempt, setAttempt] = useState(0)
  const [result, setResult] = useState({ key: null, data: null, outcome: null })

  // Every request has its own key. An answer with an older key is ignored.
  const key = `${path}#${attempt}`

  useEffect(() => {
    let cancelled = false

    api
      .get(path)
      .then((data) => {
        if (!cancelled) {
          setResult({ key, data, outcome: 'ok' })
        }
      })
      .catch((err) => {
        if (!cancelled) {
          const notFound = err instanceof ApiError && err.status === 404
          setResult({ key, data: null, outcome: notFound ? 'notfound' : 'error' })
        }
      })

    return () => {
      cancelled = true
    }
  }, [path, key])

  const retry = useCallback(() => setAttempt((current) => current + 1), [])

  // Lets a page change its own copy of the data, for example after a follow.
  const setData = useCallback((update) => {
    setResult((current) => ({ ...current, data: update(current.data) }))
  }, [])

  const ready = result.key === key

  return {
    data: ready && result.outcome === 'ok' ? result.data : null,
    loading: !ready,
    notFound: ready && result.outcome === 'notfound',
    failed: ready && result.outcome === 'error',
    retry,
    setData,
  }
}