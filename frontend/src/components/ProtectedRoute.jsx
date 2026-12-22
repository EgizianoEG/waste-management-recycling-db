import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../features/auth/AuthProvider.jsx';
import { LoadingState } from './States.jsx';

export default function ProtectedRoute({ roles }) {
  const { user, ready } = useAuth();

  if (!ready) {
    return <LoadingState label="Checking your session…" />;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (roles && !roles.includes(user.role_code)) {
    return (
      <main className="standalone-page">
        <section className="panel state-panel">
          <h1>Access not available</h1>
          <p>Your account role cannot access this page.</p>
        </section>
      </main>
    );
  }
  return <Outlet />;
}
