import { Link } from 'react-router'

/** UI-09: any path the app does not know, instead of a blank page. */
export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-4 bg-slate-50 px-4 text-center">
      <h1 className="text-2xl font-semibold text-slate-900">Page not found</h1>
      <p className="text-slate-600">There is nothing at this address.</p>
      <Link to="/" className="font-medium text-indigo-600 hover:underline">
        Back to events
      </Link>
    </div>
  )
}
