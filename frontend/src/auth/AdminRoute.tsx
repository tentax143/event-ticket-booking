import { Navigate, Outlet } from 'react-router'
import { useAuth } from './useAuth'

/** UI-07: renders admin pages only for admins; anyone else goes back to the dashboard. */
export function AdminRoute() {
  const { user } = useAuth()
  if (user?.role !== 'admin') return <Navigate to="/" replace />
  return <Outlet />
}
