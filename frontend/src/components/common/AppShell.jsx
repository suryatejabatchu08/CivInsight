import { Link, NavLink } from 'react-router-dom'

const navigation = [
  { to: '/', label: 'Home', end: true },
  { to: '/schemes', label: 'Explore schemes' },
  { to: '/chat', label: 'Chat' },
]

export default function AppShell({ children }) {
  return (
    <div className="flex min-h-screen flex-col">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="border-b border-line bg-white">
        <div className="container-width flex flex-col gap-4 py-4 sm:flex-row sm:items-center sm:justify-between">
          <Link to="/" className="brand-link inline-flex items-center gap-3 self-start sm:self-auto">
            <img src="/civinsight-mark.png" alt="" width="40" height="40" />
            <span>CivInsight</span>
          </Link>
          <nav aria-label="Main navigation" className="flex flex-wrap gap-1">
            {navigation.map(({ to, label, end }) => (
              <NavLink className="nav-link" end={end} key={to} to={to}>{label}</NavLink>
            ))}
          </nav>
        </div>
      </header>
      <main className="container-width grow" id="main-content" tabIndex={-1}>
        {children}
      </main>
      <footer className="border-t border-line bg-white">
        <div className="container-width flex flex-wrap items-center justify-between gap-3 py-6 text-sm text-muted">
          <Link className="text-link font-semibold" to="/">CivInsight</Link>
          <span>Indian government scheme discovery</span>
        </div>
      </footer>
    </div>
  )
}
