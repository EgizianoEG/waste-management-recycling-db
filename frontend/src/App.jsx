import { lazy, Suspense } from 'react';
import { Navigate, Route, Routes } from 'react-router-dom';
import AppShell from './components/AppShell.jsx';
import { ErrorBoundary, ErrorState, LoadingState } from './components/States.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
import { useAuth } from './features/auth/AuthProvider.jsx';
import { ROLE_HOME } from './navigation.js';

function lazyNamed(loadModule, exportName) {
  return lazy(() => loadModule().then((module) => ({ default: module[exportName] })));
}

const LoginPage = lazyNamed(() => import('./features/auth/AuthPages.jsx'), 'LoginPage');
const RegisterPage = lazyNamed(() => import('./features/auth/AuthPages.jsx'), 'RegisterPage');
const OtpPage = lazyNamed(() => import('./features/auth/AuthPages.jsx'), 'OtpPage');
const PublicSchedulesPage = lazyNamed(() => import('./features/auth/AuthPages.jsx'), 'PublicSchedulesPage');
const DashboardPage = lazyNamed(() => import('./features/dashboard/DashboardPage.jsx'), 'default');
const HomeRedirect = lazyNamed(() => import('./features/dashboard/DashboardPage.jsx'), 'HomeRedirect');
const AuditPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'AuditPage');
const BinsPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'BinsPage');
const FleetPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'FleetPage');
const ReferencePage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'ReferencePage');
const RelationManagerPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'RelationManagerPage');
const RoutesPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'RoutesPage');
const TripsPage = lazyNamed(() => import('./features/operations/OperationsPages.jsx'), 'TripsPage');
const MyRequestsPage = lazyNamed(() => import('./features/requests/RequestsPages.jsx'), 'MyRequestsPage');
const NewRequestPage = lazyNamed(() => import('./features/requests/RequestsPages.jsx'), 'NewRequestPage');
const RequestDetailPage = lazyNamed(() => import('./features/requests/RequestsPages.jsx'), 'RequestDetailPage');
const RequestQueuePage = lazyNamed(() => import('./features/requests/RequestsPages.jsx'), 'RequestQueuePage');
const BatchDetailPage = lazyNamed(() => import('./features/recycling/RecyclingPages.jsx'), 'BatchDetailPage');
const RecyclingPage = lazyNamed(() => import('./features/recycling/RecyclingPages.jsx'), 'RecyclingPage');
const ReportsPage = lazyNamed(() => import('./features/reports/ReportsPage.jsx'), 'default');
const MyStopsPage = lazyNamed(() => import('./features/trips/TripPages.jsx'), 'MyStopsPage');
const TripDetailPage = lazyNamed(() => import('./features/trips/TripPages.jsx'), 'TripDetailPage');

function RootRedirect() {
  const { user } = useAuth();
  return <Navigate to={user ? ROLE_HOME[user.role_code] || '/overview' : '/login'} replace />;
}

function SessionProblem() {
  const { bootstrapError, restoreSession, signOut } = useAuth();
  return (
    <main className="standalone-page">
      <section className="panel state-panel">
        <ErrorState error={bootstrapError} onRetry={restoreSession} />
        <button className="button button-secondary" type="button" onClick={signOut}>Clear saved session</button>
      </section>
    </main>
  );
}

export default function App() {
  const { ready, bootstrapError } = useAuth();
  if (!ready) return <LoadingState label="Starting Waste Management…" />;
  if (bootstrapError) return <SessionProblem />;

  return (
    <ErrorBoundary>
      <Suspense fallback={<LoadingState label="Loading workspace…" />}>
      <Routes>
        <Route path="/" element={<RootRedirect />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/otp" element={<OtpPage />} />
        <Route path="/schedules" element={<PublicSchedulesPage />} />

        <Route element={<ProtectedRoute />}>
          <Route element={<AppShell />}>
            <Route index element={<HomeRedirect />} />
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER', 'APP_ANALYST']} />}>
              <Route path="overview" element={<DashboardPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER', 'APP_DRIVER', 'APP_INSPECTOR', 'APP_ANALYST']} />}>
              <Route path="bins" element={<BinsPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER', 'APP_DRIVER', 'APP_INSPECTOR']} />}>
              <Route path="trucks" element={<FleetPage />} />
              <Route path="routes" element={<RoutesPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER', 'APP_DRIVER']} />}>
              <Route path="trips" element={<TripsPage />} />
              <Route path="trips/:tripId" element={<TripDetailPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER']} />}>
              <Route path="requests" element={<RequestQueuePage />} />
              <Route path="reference" element={<ReferencePage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER', 'APP_CITIZEN']} />}>
              <Route path="requests/:requestId" element={<RequestDetailPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_INSPECTOR']} />}>
              <Route path="recycling" element={<RecyclingPage />} />
              <Route path="batches/:batchId" element={<BatchDetailPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_ANALYST']} />}>
              <Route path="reports" element={<ReportsPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN']} />}>
              <Route path="audit" element={<AuditPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_ADMIN', 'APP_DISPATCHER']} />}>
              <Route path="relations/:kind/:parentId" element={<RelationManagerPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_DRIVER']} />}>
              <Route path="my-stops" element={<MyStopsPage />} />
            </Route>
            <Route element={<ProtectedRoute roles={['APP_CITIZEN']} />}>
              <Route path="my-requests" element={<MyRequestsPage />} />
              <Route path="new-request" element={<NewRequestPage />} />
            </Route>
            <Route path="*" element={<section className="panel state-panel"><h1>Page not found</h1><p>The requested page is not available.</p></section>} />
          </Route>
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
      </Suspense>
    </ErrorBoundary>
  );
}
