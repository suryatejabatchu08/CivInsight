import { Link } from 'react-router-dom'

const examples = [
  'What scholarships are available after Class 8?',
  'Can I get help paying for an LPG connection?',
  'How can small farmers apply for a Kisan Credit Card?',
]

export default function Home() {
  return (
    <>
      <section className="my-8 overflow-hidden rounded-3xl border border-line bg-white sm:my-12">
        <div className="h-1 bg-brand" />
        <div className="px-6 py-11 sm:px-12 sm:py-16 lg:px-16">
          <h1 className="page-title max-w-[19ch]">Find government schemes in India</h1>
          <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted">
            Look up eligibility, benefits, required documents and application steps for government schemes.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link className="action-primary" to="/schemes">Explore schemes</Link>
            <Link className="action-secondary" to="/chat">Ask a question</Link>
          </div>
        </div>
      </section>
      <section className="mb-12 grid gap-7 lg:grid-cols-[1fr_1.5fr]" aria-labelledby="example-heading">
        <div>
          <h2 className="text-2xl font-semibold" id="example-heading">Ask in your language</h2>
          <p className="mt-3 max-w-md text-muted">
            The assistant supports 13 languages, including Hindi, Telugu, Tamil, Bengali and English.
          </p>
        </div>
        <ul className="divide-y divide-line rounded-xl border border-line bg-white px-5">
          {examples.map((query) => (
            <li key={query} className="py-3">
              <Link className="text-link" to={`/chat?q=${encodeURIComponent(query)}`}>{query}</Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
