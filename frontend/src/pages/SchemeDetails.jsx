import { Link } from 'react-router-dom'

export default function SchemeDetails() {
  return (
    <section className="py-10 sm:py-14">
      <Link className="text-link mb-6 inline-block" to="/schemes">Back to schemes</Link>
      <h1 className="page-title">Scheme details</h1>
      <p className="mt-5 text-muted">Eligibility, benefits and application details will appear here.</p>
    </section>
  )
}
