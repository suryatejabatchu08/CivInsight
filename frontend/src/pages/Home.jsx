import { Link } from 'react-router-dom'

export default function Home() {
  return (
    <section className="my-8 overflow-hidden rounded-3xl border border-line bg-white sm:my-14">
      <div className="h-1 bg-brand" />
      <div className="px-6 py-11 sm:px-12 sm:py-16 lg:px-16 lg:py-20">
        <h1 className="page-title max-w-[19ch]">
          Find government schemes in India
        </h1>
        <p className="mt-5 max-w-xl text-lg leading-relaxed text-muted">
          Explore schemes and find information about eligibility, benefits and how to apply.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link className="action-primary" to="/schemes">Explore schemes</Link>
          <Link className="action-secondary" to="/chat">Ask a question</Link>
        </div>
      </div>
    </section>
  )
}
