import { Navigate, Outlet, useLocation } from 'react-router'
import { Loading } from '../components/Loading'
import { useAuth } from './useAuth'

/** Renders its pages only for a logged-in user; anyone else is sent to the login page. */
export function ProtectedRoute() {
  const { user, restoring } = useAuth()
  const location = useLocation()
  if (restoring) return <Loading label="Restoring your session…" />
  if (!user) return <Navigate to="/login" replace state={{ from: location.pathname }} />
  return <Outlet />
}
