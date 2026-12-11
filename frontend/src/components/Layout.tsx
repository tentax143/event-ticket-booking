import { Link, Outlet } from 'react-router'
import { useAuth } from '../auth/useAuth'

/** The signed-in shell: a header with the user's name, and the page below it. */
export function Layout() {
  const { user } = useAuth()
  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <Link to="/" className="font-semibold text-indigo-600">
            Event Ticket Booking
          </Link>
          <span className="text-sm text-slate-700">{user?.name}</span>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  )
}
