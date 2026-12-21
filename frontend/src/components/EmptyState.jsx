function EmptyState({ title, children }) {
  return (
    <div className="empty-state">
      {title && <h2>{title}</h2>}
      <p>{children}</p>
    </div>
  )
}

export default EmptyState