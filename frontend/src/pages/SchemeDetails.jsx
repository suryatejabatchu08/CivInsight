import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { getScheme } from '../services/schemesApi.js'

const sections = [
  ['description', 'Overview'],
  ['eligibility', 'Eligibility'],
  ['benefits', 'Benefits'],
  ['application_process', 'Application steps'],
  ['documents_required', 'Required documents'],
]

export default function SchemeDetails() {
  const { schemeId } = useParams()
  const [result, setResult] = useState(null)
  const [attempt, retry] = useState(0)

  useEffect(() => {
    const request = new AbortController()
    getScheme(schemeId, request.signal)
      .then((scheme) => setResult({ schemeId, attempt, scheme }))
      .catch((error) => {
        if (error.name !== 'AbortError') setResult({ schemeId, attempt, error })
      })
    return () => request.abort()
  }, [schemeId, attempt])

  const current = result?.schemeId === schemeId && result?.attempt === attempt ? result : null
  const scheme = current?.scheme

  return (
    <article className="max-w-4xl py-10 sm:py-14">
      <Link className="text-link mb-6 inline-block" to="/schemes">Back to schemes</Link>
      {!current && <p role="status">Loading scheme details…</p>}
      {current?.error && (
        <div role="alert">
          <h1 className="page-title">Scheme unavailable</h1>
          <p className="mt-3">{current.error.message}</p>
          {current.error.status !== 404 && <button className="text-link mt-3" onClick={() => retry(attempt + 1)}>Retry</button>}
        </div>
      )}
      {scheme && (
        <>
          <h1 className="page-title">{scheme.name}</h1>
          <p className="mt-4 text-muted">
            {[scheme.state || (scheme.scope === 'central' ? 'Central scheme' : null), ...scheme.category, scheme.status].filter(Boolean).join(' · ')}
          </p>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link className="action-primary" to={`/chat?q=${encodeURIComponent(`What should I know about ${scheme.name}?`)}`}>Ask about this scheme</Link>
            {scheme.source_url && <a className="action-secondary" href={scheme.source_url}>View source</a>}
          </div>
          {(scheme.source_updated_at || scheme.last_verified_at) && (
            <dl className="mt-6 flex flex-wrap gap-5 text-sm text-muted">
              {scheme.source_updated_at && <div><dt>Source updated</dt><dd><time dateTime={scheme.source_updated_at}>{scheme.source_updated_at.slice(0, 10)}</time></dd></div>}
              {scheme.last_verified_at && <div><dt>Last verified</dt><dd><time dateTime={scheme.last_verified_at}>{scheme.last_verified_at.slice(0, 10)}</time></dd></div>}
            </dl>
          )}
          <div className="mt-8 divide-y divide-line border-t border-line">
            {sections.map(([key, title]) => (
              <section className="py-5" key={key}>
                <h2 className="text-xl font-semibold">{title}</h2>
                <p className="mt-2 whitespace-pre-line break-words leading-relaxed text-muted">{scheme[key] || 'This information is unavailable in the catalog.'}</p>
              </section>
            ))}
          </div>
        </>
      )}
    </article>
  )
}
