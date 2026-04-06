export default function DocumentBadge({ doc }) {
  const ext = doc.name.split('.').pop()?.toUpperCase() || 'FILE';
  return (
    <span className="doc-badge" title={doc.type}>
      {ext}
    </span>
  );
}
