import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQueries, useQuery, useQueryClient } from '@tanstack/react-query';
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts';
import { get, post } from '../../api/client.js';
import { invalidateAppData } from '../../api/queryInvalidation.js';
import DataTable from '../../components/DataTable.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { ErrorState, LoadingState } from '../../components/States.jsx';
import { useAuth } from '../auth/AuthProvider.jsx';

function MetricCard({ label, value, detail, tone = 'green' }) {
  return (
    <article className={`metric-card metric-${tone}`}>
      <p>{label}</p>
      <strong>{value ?? '—'}</strong>
      {detail && <small>{detail}</small>}
    </article>
  );
}

function useMetric(path, params, enabled) {
  return useQuery({
    queryKey: ['dashboard-metric', path, params],
    queryFn: () => get(path, { ...params, limit: 1, offset: 0 }),
    enabled,
  });
}

function RequestPriorityChart({ enabled }) {
  const priorities = [
    { code: 'P1_URGENT', label: 'Urgent', color: '#dc2626' },
    { code: 'P2_HIGH', label: 'High', color: '#d97706' },
    { code: 'P3_STANDARD', label: 'Standard', color: '#0f766e' },
    { code: 'P4_LOW', label: 'Low', color: '#64748b' },
  ];
  const counts = useQueries({
    queries: priorities.map((priority) => ({
      queryKey: ['open-request-priority', priority.code],
      queryFn: () => get('/requests', { status: 'OPEN', priority: priority.code, limit: 1, offset: 0 }),
      enabled,
    })),
  });
  const rawData = priorities.map((priority, index) => ({
    name: priority.label,
    code: priority.code,
    count: counts[index].data?.total || 0,
    color: priority.color,
  }));
  const total = rawData.reduce((sum, item) => sum + item.count, 0);
  const data = rawData.map((item) => ({
    ...item,
    share: total > 0 ? `${Math.round((item.count / total) * 100)}%` : '0%',
  }));
  const chartData = total > 0
    ? data
    : [{ name: 'No open requests', code: 'EMPTY', count: 1, color: '#e2e8f0' }];
  const loading = counts.some((query) => query.isLoading);
  const failed = counts.find((query) => query.isError);

  return (
    <section className="panel priority-panel">
      <div className="section-heading">
        <h2>Open requests by priority</h2>
        {!loading && !failed && <span>{total} open</span>}
      </div>
      {loading ? <LoadingState label="Loading priority totals…" /> : failed ? <ErrorState error={failed.error} onRetry={() => counts.filter((query) => query.isError).forEach((query) => query.refetch())} /> : (
        <div className="priority-chart-layout">
          <div className="priority-chart" aria-hidden="true">
            <ResponsiveContainer width="100%" height={180}>
              <PieChart>
                <Pie
                  data={chartData}
                  dataKey="count"
                  nameKey="name"
                  innerRadius={48}
                  outerRadius={74}
                  paddingAngle={total > 0 ? 2 : 0}
                  isAnimationActive={false}
                >
                  {chartData.map((item) => <Cell key={item.code} fill={item.color} />)}
                </Pie>
                {total > 0 && (
                  <Tooltip
                    formatter={(value, name) => [
                      `${value} (${Math.round((Number(value) / total) * 100)}%)`,
                      name,
                    ]}
                  />
                )}
              </PieChart>
            </ResponsiveContainer>
            <div className="priority-chart-center">
              <strong>{total}</strong>
              <span>open</span>
            </div>
          </div>
          <DataTable
            caption="Open requests by priority"
            rows={data}
            columns={[
              {
                key: 'name',
                label: 'Priority',
                render: (value, row) => (
                  <span className="priority-label">
                    <span className="chart-swatch" style={{ backgroundColor: row.color }} aria-hidden="true" />
                    {value}
                  </span>
                ),
              },
              { key: 'count', label: 'Open requests' },
              { key: 'share', label: 'Share' },
            ]}
          />
        </div>
      )}
    </section>
  );
}

function ActionDialog({ action, onClose, onConfirm, pending, error }) {
  if (!action) return null;
  const isOffline = action === 'offline';
  return (
    <ModalDialog open title={isOffline ? 'Check for offline bins' : 'Escalate overdue requests'} onClose={onClose} className="confirm-dialog">
      <p>{isOffline
        ? 'The API will flag bins that have not sent a reading for the selected interval.'
        : 'The API will flag overdue open requests according to their persisted SLA deadlines.'}</p>
      {error && <p className="form-error" role="alert">{error.message}</p>}
      <div className="form-actions">
        <button autoFocus className="button button-secondary" type="button" onClick={onClose}>Cancel</button>
        <button className="button button-primary" type="button" onClick={onConfirm} disabled={pending}>{pending ? 'Running…' : 'Confirm check'}</button>
      </div>
    </ModalDialog>
  );
}

function OperationsOverview({ role }) {
  const adminDispatch = ['APP_ADMIN', 'APP_DISPATCHER'].includes(role);
  const queryClient = useQueryClient();
  const [action, setAction] = useState(null);
  const activeTrips = useMetric('/trips', { status: 'IN_PROGRESS' }, adminDispatch);
  const activeFleet = useMetric('/trucks', { status: 'ACTIVE' }, adminDispatch);
  const overflowBins = useMetric('/bins', { status: 'OVERFLOWING' }, adminDispatch);
  const openRequests = useMetric('/requests', { status: 'OPEN' }, adminDispatch);
  const binRows = useQuery({
    queryKey: ['dashboard-bin-alerts'],
    queryFn: () => get('/bins', { status: 'OVERFLOWING', limit: 6, offset: 0 }),
    enabled: adminDispatch,
  });
  const requestRows = useQuery({
    queryKey: ['dashboard-open-requests'],
    queryFn: () => get('/requests', { status: 'OPEN', limit: 5, offset: 0 }),
    enabled: adminDispatch,
  });
  const actionMutation = useMutation({
    mutationFn: (selectedAction) => selectedAction === 'offline'
      ? post('/maintenance/flag-offline-bins', {})
      : post('/maintenance/escalate-overdue-requests', {}),
    onSuccess: async () => {
      setAction(null);
      await invalidateAppData(queryClient);
    },
  });

  if (!adminDispatch) return <AnalystOverview />;

  const metrics = [activeTrips, activeFleet, overflowBins, openRequests];
  const error = metrics.find((query) => query.isError);

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Operations</p><h1>Operations overview</h1><p className="page-intro">Live status from the collection, fleet, bin, and service-request APIs.</p></div>
        <Link className="button button-primary" to="/trips">View collection trips</Link>
      </header>
      <section className="metric-grid" aria-label="Operational summary">
        <MetricCard label="Trips in progress" value={activeTrips.data?.total} />
        <MetricCard label="Active fleet" value={activeFleet.data?.total} tone="teal" detail="Truck status reported by the API" />
        <MetricCard label="Overflowing bins" value={overflowBins.data?.total} tone="red" />
        <MetricCard label="Open requests" value={openRequests.data?.total} tone="blue" />
      </section>
      {error && <ErrorState error={error.error} onRetry={() => metrics.filter((query) => query.isError).forEach((query) => query.refetch())} />}
      {(activeTrips.isLoading || activeFleet.isLoading || overflowBins.isLoading || openRequests.isLoading) && <LoadingState label="Loading operational summary…" />}
      <div className="dashboard-grid">
        <section className="panel">
          <div className="section-heading"><h2>Bin alerts</h2><Link className="text-link" to="/bins">View all bins</Link></div>
          {binRows.isLoading ? <LoadingState label="Loading bin alerts…" /> : binRows.isError ? <ErrorState error={binRows.error} onRetry={() => binRows.refetch()} /> : (
            <DataTable
              caption="Overflowing smart bins"
              rows={binRows.data?.items || []}
              columns={[
                { key: 'bin_code', label: 'Bin' },
                { key: 'zone_name', label: 'Zone' },
                { key: 'current_fill_pct', label: 'Fill (%)' },
                { key: 'status', label: 'Status' },
              ]}
            />
          )}
        </section>
        <section className="panel">
          <div className="section-heading"><h2>Open requests</h2><Link className="text-link" to="/requests">Request queue</Link></div>
          {requestRows.isLoading ? <LoadingState label="Loading service requests…" /> : requestRows.isError ? <ErrorState error={requestRows.error} onRetry={() => requestRows.refetch()} /> : (
            <DataTable
              caption="Open service requests"
              rows={requestRows.data?.items || []}
              columns={[
                { key: 'request_code', label: 'Request' },
                { key: 'category', label: 'Category' },
                { key: 'priority', label: 'Priority' },
                { key: 'sla_due_at', label: 'SLA due' },
              ]}
            />
          )}
        </section>
      </div>
      <RequestPriorityChart enabled={adminDispatch} />
      {role === 'APP_DISPATCHER' || role === 'APP_ADMIN' ? (
        <section className="panel action-panel">
          <div><h2>On-demand checks</h2><p>These actions call the server procedures; no status is predicted in the browser.</p></div>
          <div className="action-row">
            <button className="button button-secondary" type="button" onClick={() => { actionMutation.reset(); setAction('offline'); }}>Check offline bins</button>
            <button className="button button-secondary" type="button" onClick={() => { actionMutation.reset(); setAction('sla'); }}>Escalate overdue requests</button>
          </div>
          {actionMutation.isSuccess && <p className="notice" role="status">{actionMutation.data?.flagged_offline_count !== undefined ? `${actionMutation.data.flagged_offline_count} bins flagged offline.` : `${actionMutation.data?.escalated_request_count ?? 0} requests escalated.`}</p>}
        </section>
      ) : null}
      <ActionDialog
        action={action}
        pending={actionMutation.isPending}
        error={actionMutation.error}
        onClose={() => { setAction(null); actionMutation.reset(); }}
        onConfirm={() => actionMutation.mutate(action)}
      />
    </>
  );
}

function AnalystOverview() {
  const zones = useQuery({ queryKey: ['zone-kpis'], queryFn: () => get('/reports/kpis/zones') });
  const recycling = useQuery({ queryKey: ['recycling-kpis'], queryFn: () => get('/reports/kpis/recycling') });

  if (zones.isLoading || recycling.isLoading) return <LoadingState label="Loading analytical KPIs…" />;
  if (zones.isError) return <ErrorState error={zones.error} onRetry={() => zones.refetch()} />;
  if (recycling.isError) return <ErrorState error={recycling.error} onRetry={() => recycling.refetch()} />;

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Analytics</p><h1>Environmental overview</h1><p className="page-intro">Values and units are returned by the reporting API.</p></div>
        <Link className="button button-primary" to="/reports">Open report catalog</Link>
      </header>
      <section className="panel">
        <div className="section-heading"><h2>Zone collection KPIs</h2></div>
        <DataTable
          caption="Zone collection key performance indicators"
          rows={zones.data || []}
          columns={[
            { key: 'zone_name', label: 'Zone' },
            { key: 'total_trips', label: 'Trips' },
            { key: 'total_collected_kg', label: 'Collected (kg)' },
            { key: 'total_accepted_kg', label: 'Accepted (kg)' },
            { key: 'inbound_rejection_rate_pct', label: 'Rejected (%)' },
            { key: 'collected_kg_per_capita', label: 'Collected (kg/person)' },
          ]}
        />
      </section>
      <section className="panel">
        <div className="section-heading"><h2>Recycling center KPIs</h2></div>
        <DataTable
          caption="Recycling center key performance indicators"
          rows={recycling.data || []}
          columns={[
            { key: 'center_name', label: 'Center' },
            { key: 'total_loads', label: 'Loads' },
            { key: 'total_accepted_kg', label: 'Accepted (kg)' },
            { key: 'recycled_sale_kg', label: 'Recycled (kg)' },
            { key: 'composting_kg', label: 'Composted (kg)' },
            { key: 'net_recycling_rate_pct', label: 'Net recycling (%)' },
          ]}
        />
      </section>
    </>
  );
}

function DriverOverview() {
  const stops = useQuery({
    queryKey: ['driver-assigned-stops'],
    queryFn: () => get('/trips/driver/assigned-stops'),
  });
  if (stops.isLoading) return <LoadingState label="Loading assigned stops…" />;
  if (stops.isError) return <ErrorState error={stops.error} onRetry={() => stops.refetch()} />;
  const next = stops.data?.[0];
  return (
    <>
      <header className="page-header"><div><p className="eyebrow">Driver workspace</p><h1>Your assigned stops</h1><p className="page-intro">Stops are shown in the API’s route sequence.</p></div></header>
      {next && <section className="next-stop panel"><div><p className="eyebrow">Next stop</p><h2>{next.bin_code}</h2><p>{next.route_name} · Stop {next.stop_sequence} · {next.current_fill_pct}% full</p></div><Link className="button button-primary" to="/my-stops">Record pickup</Link></section>}
      <DataTable
        caption="Assigned driver collection stops"
        rows={stops.data || []}
        columns={[
          { key: 'trip_id', label: 'Trip' },
          { key: 'stop_sequence', label: 'Stop' },
          { key: 'bin_code', label: 'Bin' },
          { key: 'route_name', label: 'Route' },
          { key: 'current_fill_pct', label: 'Fill (%)' },
          { key: 'bin_status', label: 'Bin status' },
        ]}
        actions={(row) => <Link className="text-link" to={`/trips/${row.trip_id}`}>Open trip</Link>}
      />
    </>
  );
}

export default function DashboardPage() {
  const { user } = useAuth();
  if (user.role_code === 'APP_DRIVER') return <DriverOverview />;
  return <OperationsOverview role={user.role_code} />;
}

export function HomeRedirect() {
  const { user } = useAuth();
  if (user.role_code === 'APP_DRIVER') return <DriverOverview />;
  if (user.role_code === 'APP_CITIZEN') return <CitizenHome />;
  return <DashboardPage />;
}

function CitizenHome() {
  const requests = useQuery({
    queryKey: ['citizen-requests'],
    queryFn: () => get('/requests', { limit: 5, offset: 0 }),
  });
  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Citizen services</p><h1>My service requests</h1><p className="page-intro">Track your reports and their server-calculated SLA deadlines.</p></div>
        <Link className="button button-primary" to="/new-request">Submit a request</Link>
      </header>
      {requests.isLoading ? <LoadingState label="Loading your requests…" /> : requests.isError ? <ErrorState error={requests.error} onRetry={() => requests.refetch()} /> : (
        <section className="panel">
          <div className="table-toolbar"><p>{requests.data?.total ?? 0} requests</p></div>
          <DataTable
            caption="Your service requests"
            rows={requests.data?.items || []}
            columns={[
              { key: 'request_code', label: 'Request' },
              { key: 'category', label: 'Category' },
              { key: 'priority', label: 'Priority' },
              { key: 'status', label: 'Status' },
              { key: 'sla_due_at', label: 'SLA due' },
            ]}
            actions={(row) => <Link className="text-link" to={`/requests/${row.request_id}`}>View history</Link>}
          />
        </section>
      )}
      <section className="panel"><div className="section-heading"><h2>Collection schedule</h2><Link className="text-link" to="/schedules">Browse public schedules</Link></div><p>Schedules are available without signing in.</p></section>
    </>
  );
}
