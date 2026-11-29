# API contract

All paths are relative to the API origin and use the `/api` prefix. No account, cookie, or server-side chat session is required. The interactive schema is available at `/docs`.

| Method and path | HTTP 200 body | Other application responses |
| --- | --- | --- |
| `POST /api/chat` | `ChatResponse` | 422 invalid input, 503 retrieval or generation unavailable |
| `GET /api/schemes` | `{items, page, page_size, total}` | 422 invalid query, 503 catalog unavailable |
| `GET /api/schemes/{scheme_id}` | `SchemeRecord` | 404 unknown ID, 422 malformed ID, 503 catalog unavailable |
| `GET /api/scheme-filters` | `{states, categories}` | 503 catalog unavailable |
| `GET /api/languages` | Array of `{code, name}` | |
| `GET /api/health` | `{status: "ok", version, retrieval}` | |

## Chat

```json
{
  "message": "Suggest scholarships for engineering students",
  "language": "en",
  "filters": {"state": "Telangana", "category": "Education"},
  "history": []
}
```

`message` accepts 1–2,000 characters after trimming. `language` defaults to `en` and must be in the languages response. `filters` defaults to an empty object. `history` defaults to an empty array and accepts up to eight entries in oldest-first order, each with a `role` of `user` or `assistant` and a `content` string of 1–2,000 trimmed characters. The caller owns any history retention and truncation.

```json
{
  "answer": "Generated grounded answer",
  "language": "en",
  "sources": [
    {
      "citation_id": 1,
      "scheme_id": "scheme-001",
      "scheme_name": "Example scheme",
      "section": "eligibility",
      "source_url": null
    }
  ],
  "status": "success"
}
```

- `success` is reserved for generated answers. Citations use one-based numeric IDs and correspond to chunks used in the answer.
- `no_results` returns an empty answer and no sources when retrieval returns no chunks.
- `placeholder` identifies the development-only synthetic response. The text is in English and the response carries the requested language code.
- Source URLs can be null. Citation sections are `description`, `eligibility`, `benefits`, `application_process`, and `documents_required`.

## Catalog and filters

`GET /api/schemes` accepts `page` (default 1), `page_size` (default 20, range 1–100), `q`, `state`, and `category`. Order is case-insensitive scheme name, then scheme ID. `total` counts matches before pagination. A page beyond the end returns an empty `items` array. `q` is a case-insensitive substring of the scheme name or description. `scheme_id` uses up to 160 ASCII alphanumeric, underscore, or hyphen characters.

Catalog and retrieval filters combine with AND. `state` is a case-insensitive exact state name and also includes schemes explicitly marked Central. State schemes without a named state are excluded when a state is specified. `category` is a case-insensitive substring of any one category label, so `Education` matches `Education & Learning`. Each text filter accepts 1–120 trimmed characters. Omitted filters and null chat filter fields are unrestricted. The catalog also accepts `active_only=true` for records explicitly marked active. `GET /api/scheme-filters` returns sorted arrays of actual state names and category labels for use in filter controls.

`SchemeRecord` exposes `scheme_id`, `name`, `description`, `eligibility`, `benefits`, `application_process`, `documents_required`, `state`, `category` (array of labels), `source_url`, `status`, `source_updated_at`, `last_verified_at`, and `content_hash`. Dates are ISO 8601 date or date-time strings when supplied. The content hash is a 64-character lowercase hexadecimal SHA-256 digest.

Records also expose jurisdiction as nullable `scope` (`central` or `state`) and available `tags`. Unknown status and state are common in the snapshot. Explicitly archived records can be browsed by ID and are omitted from retrieval.

## Service status and errors

`GET /api/health` checks API liveness. The `retrieval` field is `ready` for a reachable Qdrant collection compatible with the bound SQLite catalog, `unavailable` if this check fails, and `mock` for the opt-in fixture.

```json
{
  "error": {
    "code": "retrieval_unavailable",
    "message": "Set QDRANT_URL and ingest the catalog first."
  }
}
```

Clients can branch on machine codes `invalid_request`, `scheme_not_found`, `catalog_unavailable`, `retrieval_unavailable`, and `generation_unavailable`. Validation errors identify fields without echoing the submitted values.
