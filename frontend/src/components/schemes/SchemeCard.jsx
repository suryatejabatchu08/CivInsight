import { Link } from 'react-router-dom'

export default function SchemeCard({ scheme }) {
  const area = scheme.state || (scheme.scope === 'central' ? 'Central scheme' : null)
  return (
    <article className="flex flex-col gap-3 rounded-xl border border-line bg-white p-5">
      {area && <p className="text-sm text-muted">{area}</p>}
      <h2 className="text-xl font-semibold">
        <Link className="text-link" to={`/schemes/${encodeURIComponent(scheme.scheme_id)}`}>{scheme.name}</Link>
      </h2>
      {scheme.description && <p className="line-clamp-3 text-muted">{scheme.description}</p>}
      {scheme.category.length > 0 && (
        <p className="mt-auto pt-1 text-sm text-muted">{scheme.category.join(' · ')}</p>
      )}
    </article>
  )
}
