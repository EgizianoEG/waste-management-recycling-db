import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { get, post, remove } from '../../api/client.js';
import { useAuth } from '../auth/AuthProvider.jsx';
import DataTable from '../../components/DataTable.jsx';
import FormDialog from '../../components/FormDialog.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { ErrorState, LoadingState } from '../../components/States.jsx';
import ResourcePage from './ResourcePage.jsx';
import { RESOURCE_DEFINITIONS } from './resourceDefinitions.js';

function BinTools() {
  const queryClient = useQueryClient();
  const bins = useQuery({
    queryKey: ['bin-tools'],
    queryFn: () => get('/bins', { limit: 200, offset: 0 }),
  });
  const [binId, setBinId] = useState('');
  const [readingOpen, setReadingOpen] = useState(false);
  const [offlineOpen, setOfflineOpen] = useState(false);
  const reading = useMutation({
    mutationFn: (values) => post(`/bins/${binId}/readings`, values),
    onSuccess: async () => {
      setReadingOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['resource', '/bins'] });
      await queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });
  const offline = useMutation({
    mutationFn: (values) => post('/maintenance/flag-offline-bins', values),
    onSuccess: async () => {
      setOfflineOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['resource', '/bins'] });
      await queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
  });
  const readingFields = [
    { name: 'measured_distance_cm', label: 'Measured distance (cm)', type: 'number', required: true, min: 0, step: 'any' },
    { name: 'temperature_c', label: 'Temperature (°C)', type: 'number', step: 'any' },
    { name: 'battery_pct', label: 'Battery (%)', type: 'number', min: 0, max: 100, step: 'any' },
    { name: 'is_tilted', label: 'Tilt detected', type: 'checkbox' },
    { name: 'rssi_dbm', label: 'Signal strength (dBm)', type: 'number', step: 1 },
  ];

  return (
    <section className="panel action-panel">
      <div><h2>Sensor and health actions</h2><p>Fill percentage and resulting status are calculated by the API.</p></div>
      {bins.isError ? <ErrorState error={bins.error} onRetry={() => bins.refetch()} /> : (
        <div className="action-row">
          <div className="field compact-field">
            <label htmlFor="reading-bin">Bin for new reading</label>
            <select id="reading-bin" value={binId} onChange={(event) => setBinId(event.target.value)}>
              <option value="">Choose a bin</option>
              {(bins.data?.items || []).map((bin) => <option key={bin.bin_id} value={bin.bin_id}>{bin.bin_code} · {bin.zone_name}</option>)}
            </select>
          </div>
          <button className="button button-secondary" type="button" disabled={!binId || bins.isLoading} onClick={() => { reading.reset(); setReadingOpen(true); }}>Record sensor reading</button>
          <button className="button button-secondary" type="button" onClick={() => { offline.reset(); setOfflineOpen(true); }}>Check offline bins</button>
        </div>
      )}
      {reading.isSuccess && <p className="notice" role="status">Reading saved. Fill and status were returned by the API.</p>}
      {offline.isSuccess && <p className="notice" role="status">{offline.data?.flagged_offline_count ?? 0} bins flagged offline.</p>}
      <FormDialog
        open={readingOpen}
        title="Record a sensor reading"
        fields={readingFields}
        submitLabel="Save reading"
        isPending={reading.isPending}
        error={reading.error}
        onClose={() => setReadingOpen(false)}
        onSubmit={(values) => reading.mutateAsync(values)}
      />
      <ModalDialog open={offlineOpen} title="Check offline bins?" onClose={() => setOfflineOpen(false)} className="confirm-dialog">
        <p>The API will flag bins without a reading in the last 24 hours.</p>
        {offline.error && <p className="form-error" role="alert">{offline.error.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" autoFocus type="button" onClick={() => setOfflineOpen(false)}>Cancel</button>
          <button className="button button-primary" type="button" disabled={offline.isPending} onClick={() => offline.mutate({})}>{offline.isPending ? 'Checking…' : 'Run check'}</button>
        </div>
      </ModalDialog>
    </section>
  );
}

export function BinsPage() {
  const { user } = useAuth();
  const canWriteBins = ['APP_ADMIN', 'APP_DISPATCHER'].includes(user?.role_code);
  return (
    <>
      {canWriteBins && <BinTools />}
      <ResourcePage definition={RESOURCE_DEFINITIONS.bins} />
    </>
  );
}

export function FleetPage() {
  return <ResourcePage definition={RESOURCE_DEFINITIONS.trucks} />;
}

export function RoutesPage() {
  return <ResourcePage definition={RESOURCE_DEFINITIONS.routes} />;
}

export function TripsPage() {
  return <ResourcePage definition={RESOURCE_DEFINITIONS.trips} />;
}

const referenceTabs = [
  ['zones', 'Zones'],
  ['wasteCodes', 'Waste codes'],
  ['wasteStreams', 'Waste streams'],
  ['centers', 'Recycling centers'],
];

export function ReferencePage() {
  const [active, setActive] = useState('zones');
  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Administration</p><h1>Reference data</h1><p className="page-intro">Maintain shared codes and facilities used by operational workflows.</p></div>
      </header>
      <nav className="segmented-nav" aria-label="Reference data categories">
        {referenceTabs.map(([key, label]) => (
          <button
            key={key}
            className={`segment-button${active === key ? ' segment-active' : ''}`}
            type="button"
            aria-pressed={active === key}
            onClick={() => setActive(key)}
          >
            {label}
          </button>
        ))}
      </nav>
      <ResourcePage definition={RESOURCE_DEFINITIONS[active]} inline />
    </>
  );
}

export function AuditPage() {
  const definition = {
    title: 'Audit trail',
    description: 'Read-only record of privileged system changes.',
    endpoint: '/audit-logs',
    idKey: 'audit_log_id',
    roles: ['APP_ADMIN'],
    columns: [
      { key: 'logged_at', label: 'Logged at' },
      { key: 'actor_email', label: 'Actor' },
      { key: 'actor_role_code', label: 'Role' },
      { key: 'table_name', label: 'Table' },
      { key: 'record_pk', label: 'Record' },
      { key: 'action', label: 'Action' },
    ],
    filters: [
      { name: 'table_name', label: 'Table name' },
      { name: 'action', label: 'Action', options: ['INSERT', 'UPDATE', 'DELETE'] },
    ],
  };
  return <ResourcePage definition={definition} />;
}

const relationDefinitions = {
  'truck-streams': {
    title: 'Truck stream compatibility',
    columns: [
      { key: 'waste_stream_id', label: 'Waste stream ID' },
      { key: 'created_at', label: 'Added at' },
    ],
    fields: [
      { name: 'waste_stream_id', label: 'Waste stream', type: 'select', required: true, optionsEndpoint: '/waste-streams', valueKey: 'waste_stream_id', labelKey: 'name' },
    ],
    listPath: (id) => `/trucks/${id}/streams`,
    addPath: (id) => `/trucks/${id}/streams`,
    deletePath: (id, row) => `/trucks/${id}/streams/${row.waste_stream_id}`,
    deleteDescription: 'This permanently removes the compatibility link. Trips and truck history are retained.',
  },
  'route-stops': {
    title: 'Ordered route stops',
    columns: [
      { key: 'stop_sequence', label: 'Stop order' },
      { key: 'bin_code', label: 'Bin' },
      { key: 'estimated_service_min', label: 'Service time (min)' },
      { key: 'arm_side', label: 'Collection arm' },
    ],
    fields: [
      { name: 'bin_id', label: 'Bin', type: 'select', required: true, optionsEndpoint: '/bins', valueKey: 'bin_id', labelKey: 'bin_code' },
      { name: 'stop_sequence', label: 'Stop sequence', type: 'number', required: true, min: 1, step: 1 },
      { name: 'estimated_service_min', label: 'Estimated service time (min)', type: 'number', min: 1, step: 1 },
      { name: 'arm_side', label: 'Collection arm', type: 'select', options: ['L', 'R'] },
    ],
    listPath: (id) => `/routes/${id}/stops`,
    addPath: (id) => `/routes/${id}/stops`,
    deletePath: (id, row) => `/routes/${id}/stops/${row.bin_id}`,
    deleteDescription: 'This permanently removes this stop from the route template. Collection history is retained.',
  },
};

export function RelationManagerPage() {
  const { kind, parentId } = useParams();
  const definition = relationDefinitions[kind];
  const queryClient = useQueryClient();
  const [formOpen, setFormOpen] = useState(false);
  const [deleteRow, setDeleteRow] = useState(null);
  const rows = useQuery({
    queryKey: ['relations', kind, parentId],
    queryFn: () => get(definition.listPath(parentId)),
    enabled: Boolean(definition),
  });
  const addMutation = useMutation({
    mutationFn: (values) => post(definition.addPath(parentId), values),
    onSuccess: async () => {
      setFormOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['relations', kind, parentId] });
    },
  });
  const deleteMutation = useMutation({
    mutationFn: () => remove(definition.deletePath(parentId, deleteRow)),
    onSuccess: async () => {
      setDeleteRow(null);
      await queryClient.invalidateQueries({ queryKey: ['relations', kind, parentId] });
    },
  });

  if (!definition) {
    return <section className="panel state-panel"><h1>Unknown relationship</h1><Link to="/overview">Return to overview</Link></section>;
  }

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Operations</p><h1>{definition.title}</h1><p className="page-intro">Parent record ID: {parentId}</p></div>
        <button className="button button-primary" type="button" onClick={() => { addMutation.reset(); setFormOpen(true); }}>Add link</button>
      </header>
      <section className="panel">
        {rows.isLoading ? <LoadingState label={`Loading ${definition.title.toLowerCase()}…`} /> : rows.isError ? <ErrorState error={rows.error} onRetry={() => rows.refetch()} /> : (
          <DataTable
            caption={definition.title}
            rows={rows.data || []}
            columns={definition.columns}
            actions={(row) => <button className="button button-quiet danger-link" type="button" onClick={() => { deleteMutation.reset(); setDeleteRow(row); }}>Remove</button>}
          />
        )}
      </section>
      <FormDialog
        open={formOpen}
        title={`Add ${kind === 'route-stops' ? 'route stop' : 'compatible stream'}`}
        fields={definition.fields}
        submitLabel="Add link"
        isPending={addMutation.isPending}
        error={addMutation.error}
        onClose={() => setFormOpen(false)}
        onSubmit={(values) => addMutation.mutateAsync(values)}
      />
      <ModalDialog open={Boolean(deleteRow)} title="Remove this link?" onClose={() => setDeleteRow(null)} className="confirm-dialog">
        <p>{definition.deleteDescription}</p>
        {deleteMutation.error && <p className="form-error" role="alert">{deleteMutation.error.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" autoFocus onClick={() => setDeleteRow(null)}>Cancel</button>
          <button className="button button-danger" type="button" disabled={deleteMutation.isPending} onClick={() => deleteMutation.mutate()}>{deleteMutation.isPending ? 'Removing…' : 'Remove link'}</button>
        </div>
      </ModalDialog>
    </>
  );
}
