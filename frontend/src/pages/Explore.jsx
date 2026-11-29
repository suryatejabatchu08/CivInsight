import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import SchemeCard from '../components/schemes/SchemeCard.jsx'
import { getSchemeFilters, listSchemes } from '../services/schemesApi.js'

const pageSize = 12
const field = 'w-full rounded-lg border border-line bg-white px-3 py-2.5 text-ink'

export default function Explore() {
  const [params, setParams] = useSearchParams()
  const q = params.get('q') || ''
  const state = params.get('state') || ''
  const category = params.get('category') || ''
  const activeOnly = params.get('active_only') === 'true'
  const page = Math.max(1, Number.parseInt(params.get('page'), 10) || 1)
  const [facets, setFacets] = useState(null)
  const [facetError, setFacetError] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)
  const [attempt, retry] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const request = new AbortController()
    setFacetError(false)
    getSchemeFilters(request.signal).then(setFacets).catch((err) => {
      if (err.name !== 'AbortError') setFacetError(true)
    })
    return () => request.abort()
  }, [attempt])

  useEffect(() => {
    const request = new AbortController()
    setLoading(true)
    setError(null)
    listSchemes({ q, state, category, activeOnly, page, pageSize, signal: request.signal })
      .then((data) => { setResult(data); setLoading(false) })
      .catch((err) => {
        if (err.name !== 'AbortError') { setError(err.message); setLoading(false) }
      })
    return () => request.abort()
  }, [q, state, category, activeOnly, page, attempt])

  function applyFilters(event) {
    event.preventDefault()
    const next = new URLSearchParams()
    for (const [key, value] of new FormData(event.currentTarget)) {
      if (value.trim()) next.set(key, value.trim())
    }
    setParams(next)
  }

  function goToPage(nextPage) {
    setParams((current) => {
      const next = new URLSearchParams(current)
      next.set('page', String(nextPage))
      return next
    })
  }

  const pages = result ? Math.ceil(result.total / pageSize) : 0

  return (
    <section className="py-10 sm:py-14">
      <h1 className="page-title">Explore schemes</h1>
      <form className="mt-7 grid gap-4 rounded-xl border border-line bg-white p-5 sm:grid-cols-2 lg:grid-cols-4"
        key={`${q}|${state}|${category}|${activeOnly}`} onSubmit={applyFilters}>
        <label className="space-y-2 text-sm font-medium lg:col-span-2">
          <span>Search schemes</span>
          <input className={field} name="q" type="search" maxLength={120} defaultValue={q} placeholder="Scheme name or keyword" />
        </label>
        <label className="space-y-2 text-sm font-medium">
          <span>State or territory</span>
          <select className={field} name="state" defaultValue={state}>
            <option value="">All locations</option>
            {state && !facets?.states.includes(state) && <option>{state}</option>}
            {facets?.states.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <label className="space-y-2 text-sm font-medium">
          <span>Category</span>
          <select className={field} name="category" defaultValue={category}>
            <option value="">All categories</option>
            {category && !facets?.categories.includes(category) && <option>{category}</option>}
            {facets?.categories.map((value) => <option key={value}>{value}</option>)}
          </select>
        </label>
        <div className="flex flex-wrap items-center gap-4 sm:col-span-2 lg:col-span-4">
          <label className="inline-flex items-center gap-2 text-sm">
            <input type="checkbox" name="active_only" value="true" defaultChecked={activeOnly} />
            Listed as active
          </label>
          <button type="submit" className="action-primary">Apply filters</button>
          <button type="button" className="text-link" onClick={(event) => {
            event.currentTarget.form.reset()
            setParams({})
          }}>Clear</button>
        </div>
        {facetError && <p className="text-sm text-muted sm:col-span-2">Filter options could not be loaded.</p>}
      </form>
      <div className="mt-7" aria-live="polite">
        {loading && <p role="status">Loading schemes…</p>}
        {!loading && error && (
          <div role="alert"><p>{error}</p><button className="text-link mt-2" onClick={() => retry(attempt + 1)}>Retry</button></div>
        )}
        {!loading && !error && result && (
          <>
            <p className="mb-4 text-muted">{result.total.toLocaleString()} matching {result.total === 1 ? 'scheme' : 'schemes'}</p>
            {result.items.length === 0 && <p>There are no schemes on this page. Try clearing a filter or returning to page 1.</p>}
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {result.items.map((scheme) => <SchemeCard key={scheme.scheme_id} scheme={scheme} />)}
            </div>
            {(pages > 1 || page > 1) && (
              <nav className="mt-6 flex flex-wrap items-center gap-4" aria-label="Scheme listing pages">
                <button className="action-secondary disabled:opacity-50" disabled={page <= 1} onClick={() => goToPage(Math.min(page - 1, pages || 1))}>Previous</button>
                <span className="text-sm">Page {page}{pages > 0 && ` of ${pages}`}</span>
                <button className="action-secondary disabled:opacity-50" disabled={page >= pages} onClick={() => goToPage(page + 1)}>Next</button>
              </nav>
            )}
          </>
        )}
      </div>
    </section>
  )
}
