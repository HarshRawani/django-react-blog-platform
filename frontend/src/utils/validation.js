// Letters and digits from any language, plus _ . @ + - (the same idea as Django).
// The server still does the strict check.
const USERNAME_PATTERN = /^[\p{L}\p{N}_.@+-]+$/u
// Only the shape: something, an @, something. The server checks the rest.
const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+$/

// Each function returns an error message, or '' when the value is fine.

export function validateUsername(value) {
  const username = value.trim()
  if (!username) {
    return 'Please enter a username.'
  }
  if (username.length > 150) {
    return 'Username must be 150 characters or fewer.'
  }
  if (!USERNAME_PATTERN.test(username)) {
    return 'Username can only contain letters, numbers and @ . + - _ (no spaces).'
  }
  return ''
}

export function validateEmail(value) {
  const email = value.trim()
  if (!email) {
    return 'Please enter your email address.'
  }
  if (email.length > 254) {
    return 'Email address is too long.'
  }
  if (!EMAIL_PATTERN.test(email)) {
    return 'Please enter a valid email address.'
  }
  return ''
}

export function validatePassword(value) {
  if (!value) {
    return 'Please enter a password.'
  }
  if (value.length < 8) {
    return 'Password must be at least 8 characters.'
  }
  return ''
}

// fields: the form's fields in screen order, as [errorKey, elementId] pairs.
// Moves the keyboard focus to the first field that has an error.
export function focusFirstError(errors, fields) {
  const match = fields.find(([key]) => errors[key])
  if (match) {
    document.getElementById(match[1])?.focus()
  }
}