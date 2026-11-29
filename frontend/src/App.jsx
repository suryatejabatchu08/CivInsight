import { Link, Route, Routes } from 'react-router-dom'
import AppShell from './components/common/AppShell.jsx'
import Chat from './pages/Chat.jsx'
import Explore from './pages/Explore.jsx'
import Home from './pages/Home.jsx'
import SchemeDetails from './pages/SchemeDetails.jsx'

export default function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/schemes" element={<Explore />} />
        <Route path="/schemes/:schemeId" element={<SchemeDetails />} />
        <Route path="/chat" element={<Chat />} />
        <Route
          path="*"
          element={
            <section className="py-14">
              <h1 className="page-title">Page unavailable</h1>
              <Link className="text-link mt-6 inline-block" to="/">Return home</Link>
            </section>
          }
        />
      </Routes>
    </AppShell>
  )
}
