import { apiRequest } from './api.js'

export function listSchemes({ q, state, category, page, pageSize, activeOnly, signal } = {}) {
  const params = new URLSearchParams()
  for (const [name, value] of Object.entries({ q, state, category, page, page_size: pageSize, active_only: activeOnly })) {
    if (value !== undefined && value !== null && value !== '') params.set(name, value)
  }
  const query = params.size ? `?${params}` : ''
  return apiRequest(`/schemes${query}`, { signal })
}

export const getScheme = (schemeId, signal) =>
  apiRequest(`/schemes/${encodeURIComponent(schemeId)}`, { signal })

export const getSchemeFilters = (signal) => apiRequest('/scheme-filters', { signal })
