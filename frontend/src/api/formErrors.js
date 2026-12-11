import { ApiError } from './client.js'

// Turns Django's field errors, such as { password: ['Too short.', 'Too common.'] },
// into one sentence per field: { password: 'Too short. Too common.' }
export function getFieldErrors(error) {
  const result = {}
  if (
    !(error instanceof ApiError) ||
    error.status !== 400 ||
    !error.data ||
    typeof error.data !== 'object' ||
    Array.isArray(error.data)
  ) {
    return result
  }
  for (const [field, messages] of Object.entries(error.data)) {
    result[field] = Array.isArray(messages) ? messages.join(' ') : String(messages)
  }
  return result
}