// 2026-12-11T10:30:00Z  ->  "Dec 11, 2026" (in the reader's own language and time zone)
export function formatDate(isoString) {
  return new Date(isoString).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

// pluralize(1, 'like') -> "1 like", pluralize(3, 'like') -> "3 likes"
export function pluralize(count, word) {
  return `${count} ${word}${count === 1 ? '' : 's'}`
}

// 2026-12-11T10:30:00Z  ->  "December 2026"
export function formatMonthYear(isoString) {
  return new Date(isoString).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'long',
  })
}