import { useCallback, useState } from 'react'

// Holds a form's errors by field name, such as { username: 'Taken.' },
// and a function that clears one field's error when the user edits it.
export function useFieldErrors() {
  const [fieldErrors, setFieldErrors] = useState({})

  const clearError = useCallback((name) => {
    setFieldErrors((current) =>
      current[name] ? { ...current, [name]: '' } : current,
    )
  }, [])

  return { fieldErrors, setFieldErrors, clearError }
}