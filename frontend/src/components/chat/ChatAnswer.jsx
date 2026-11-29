import { Fragment } from 'react'
import { Link } from 'react-router-dom'

const inlinePattern = /(\[\d+\]|\*\*[^*\n]+\*\*|\x60[^\x60\n]+\x60|\*[^*\n]+\*)/g

function Inline({ text, sources, id }) {
  return text.split(inlinePattern).map((part, index) => {
    const citation = part.match(/^\[(\d+)\]$/)
    const source = citation && sources.find(({ citation_id }) => citation_id === Number(citation[1]))
    if (source) {
      return <a className="text-link ml-0.5 font-semibold" href={`#source-${id}-${source.citation_id}`} key={index}>{part}</a>
    }
    if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      return <strong key={index}>{part.slice(2, -2)}</strong>
    }
    if (part.charCodeAt(0) === 96 && part.charCodeAt(part.length - 1) === 96 && part.length > 2) {
      return <code className="rounded bg-surface px-1" key={index}>{part.slice(1, -1)}</code>
    }
    if (part.startsWith('*') && part.endsWith('*') && part.length > 2) {
      return <em key={index}>{part.slice(1, -1)}</em>
    }
    return <Fragment key={index}>{part}</Fragment>
  })
}

function Markdown({ text, sources, id }) {
  const blocks = []
  for (const rawLine of text.split('\n')) {
    const line = rawLine.trim()
    if (!line) continue
    const list = line.match(/^([-*+]|\d+\.)\s+(.*)$/)
    if (list) {
      const type = /^\d/.test(list[1]) ? 'ol' : 'ul'
      if (blocks.at(-1)?.type === type) blocks.at(-1).items.push(list[2])
      else blocks.push({ type, items: [list[2]] })
    } else {
      const heading = line.match(/^#{1,6}\s+(.+)/)
      blocks.push({ type: heading ? 'h3' : 'p', items: [heading?.[1] || line] })
    }
  }
  return blocks.map(({ type: Tag, items }, index) =>
    Tag === 'ol' || Tag === 'ul' ? (
      <Tag className={Tag === 'ol' ? 'list-decimal space-y-1 pl-6' : 'list-disc space-y-1 pl-6'} key={index}>
        {items.map((item, itemIndex) => (
          <li key={itemIndex}><Inline text={item} sources={sources} id={id} /></li>
        ))}
      </Tag>
    ) : (
      <Tag className={Tag === 'h3' ? 'font-semibold' : undefined} key={index}>
        <Inline text={items[0]} sources={sources} id={id} />
      </Tag>
    ),
  )
}

function officialUrl(value) {
  try {
    const url = new URL(value)
    return ['http:', 'https:'].includes(url.protocol) ? url.href : null
  } catch {
    return null
  }
}

export default function ChatAnswer({ id, response, onSpeak }) {
  const { answer, sources, status, language } = response
  const preview = status === 'placeholder'
  return (
    <div className="min-w-0 space-y-4 rounded-2xl rounded-tl-sm border border-line bg-white px-4 py-3 leading-relaxed sm:px-5">
      {preview && <p className="text-sm font-medium text-muted">Development preview with synthetic evidence</p>}
      {status === 'no_results' ? (
        <p>The scheme search found no sources for this question. Try changing the filters or including the scheme name.</p>
      ) : (
        <div className="space-y-2 break-words" lang={preview ? 'en' : language}>
          <Markdown text={answer} sources={sources} id={id} />
        </div>
      )}
      {sources.length > 0 && (
        <div className="border-t border-line pt-3">
          <h3 className="mb-2 text-sm font-semibold">Sources</h3>
          <ul className="grid gap-2 sm:grid-cols-2">
            {sources.map((source) => {
              const url = officialUrl(source.source_url)
              return (
                <li className="scroll-mt-4 rounded-lg border border-line bg-surface p-3 text-sm" id={`source-${id}-${source.citation_id}`} key={source.citation_id}>
                  <p className="break-words font-semibold">[{source.citation_id}] {source.scheme_name}</p>
                  <p className="mt-1 capitalize text-muted">{source.section.replaceAll('_', ' ')}</p>
                  {!preview && (
                    <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1">
                      <Link className="text-link" to={`/schemes/${encodeURIComponent(source.scheme_id)}`}>Scheme details</Link>
                      {url && <a className="text-link" href={url} target="_blank" rel="noreferrer">Official source</a>}
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        </div>
      )}
      {onSpeak && answer && !preview && (
        <button className="text-link text-sm font-medium" type="button" onClick={() => onSpeak(answer, language)}>Read aloud</button>
      )}
    </div>
  )
}
