import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { get, patch, post } from '../../api/client.js';
import DataTable from '../../components/DataTable.jsx';
import FormDialog from '../../components/FormDialog.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { ErrorState, LoadingState } from '../../components/States.jsx';

const INTAKE_FIELDS = [
  { name: 'trip_id', label: 'Incoming trip', type: 'select', required: true, optionsEndpoint: '/recycling/incoming-trips', valueKey: 'trip_id', labelKey: 'route_code' },
  { name: 'center_id', label: 'Recycling center', type: 'select', required: true, optionsEndpoint: '/recycling-centers', valueKey: 'center_id', labelKey: 'name' },
  { name: 'inspector_id', label: 'Inspector', type: 'select', required: true, optionsEndpoint: '/inspectors', valueKey: 'employee_id', labelKey: 'employee_code' },
  { name: 'batch_id', label: 'Batch ID', type: 'number', min: 1, step: 1 },
  { name: 'gross_weight_kg', label: 'Gross weight (kg)', type: 'number', required: true, min: 0, exclusiveMin: true, step: 'any' },
  { name: 'tare_weight_kg', label: 'Tare weight (kg)', type: 'number', required: true, min: 0, step: 'any' },
  { name: 'rejected_weight_kg', label: 'Rejected weight (kg)', type: 'number', min: 0, step: 'any' },
  { name: 'contamination_pct', label: 'Contamination (%)', type: 'number', min: 0, max: 100, step: 'any' },
  { name: 'has_prohibitive_item', label: 'Prohibitive item found', type: 'checkbox' },
  { name: 'inspection_decision', label: 'Inspection decision', type: 'select', options: ['ACCEPTED', 'PARTIAL_REJECT', 'FULL_REJECT'] },
];

const BATCH_FIELDS = [
  { name: 'center_id', label: 'Recycling center', type: 'select', required: true, optionsEndpoint: '/recycling-centers', valueKey: 'center_id', labelKey: 'name' },
  { name: 'inspector_id', label: 'Inspector', type: 'select', required: true, optionsEndpoint: '/inspectors', valueKey: 'employee_id', labelKey: 'employee_code' },
  { name: 'batch_status', label: 'Initial status', type: 'select', options: ['OPEN', 'SORTING'] },
];

function RecyclingKpis() {
  const query = useQuery({
    queryKey: ['recycling-kpis'],
    queryFn: () => get('/reports/kpis/recycling'),
  });
  if (query.isLoading) return <LoadingState label="Loading recycling KPIs…" />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;
  return (
    <section className="panel">
      <div className="section-heading"><h2>Recycling center KPIs</h2></div>
      <DataTable
        caption="Recycling center KPIs"
        rows={query.data || []}
        columns={[
          { key: 'center_name', label: 'Center' },
          { key: 'total_loads', label: 'Loads' },
          { key: 'total_accepted_kg', label: 'Accepted (kg)' },
          { key: 'recycled_sale_kg', label: 'Recycled (kg)' },
          { key: 'composting_kg', label: 'Composted (kg)' },
          { key: 'landfill_residue_kg', label: 'Landfill residue (kg)' },
          { key: 'net_recycling_rate_pct', label: 'Net recycling (%)' },
        ]}
      />
    </section>
  );
}

export function RecyclingPage() {
  const queryClient = useQueryClient();
  const [active, setActive] = useState('incoming');
  const [intakeOpen, setIntakeOpen] = useState(false);
  const [intakeInitial, setIntakeInitial] = useState({});
  const [batchOpen, setBatchOpen] = useState(false);
  const [lastIntake, setLastIntake] = useState(null);
  const incoming = useQuery({
    queryKey: ['incoming-trips'],
    queryFn: () => get('/recycling/incoming-trips'),
    enabled: active === 'incoming',
  });
  const loads = useQuery({
    queryKey: ['intake-loads'],
    queryFn: () => get('/intake-loads', { limit: 50, offset: 0 }),
    enabled: active === 'loads',
  });
  const batches = useQuery({
    queryKey: ['batches'],
    queryFn: () => get('/batches', { limit: 50, offset: 0 }),
    enabled: active === 'batches',
  });
  const intake = useMutation({
    mutationFn: (values) => post('/intake-loads', values),
    onSuccess: async (result) => {
      setIntakeOpen(false);
      setLastIntake(result);
      await queryClient.invalidateQueries({ queryKey: ['intake-loads'] });
      await queryClient.invalidateQueries({ queryKey: ['incoming-trips'] });
      await queryClient.invalidateQueries({ queryKey: ['recycling-kpis'] });
    },
  });
  const batch = useMutation({
    mutationFn: (values) => post('/batches', values),
    onSuccess: async () => {
      setBatchOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
  });

  const tabs = [
    ['incoming', 'Incoming trips'],
    ['loads', 'Intake loads'],
    ['batches', 'Processing batches'],
  ];
  const currentQuery = active === 'incoming' ? incoming : active === 'loads' ? loads : batches;

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Facility operations</p><h1>Recycling operations</h1><p className="page-intro">Record intake and processing; display the inspection decisions and mass-balance results returned by the API.</p></div>
        <div className="action-row">
          <button className="button button-secondary" type="button" onClick={() => { intake.reset(); setIntakeInitial({}); setIntakeOpen(true); }}>Record intake</button>
          <button className="button button-primary" type="button" onClick={() => { batch.reset(); setBatchOpen(true); }}>Create batch</button>
        </div>
      </header>
      <RecyclingKpis />
      <nav className="segmented-nav" aria-label="Recycling records">
        {tabs.map(([key, label]) => <button key={key} type="button" aria-pressed={active === key} className={`segment-button${active === key ? ' segment-active' : ''}`} onClick={() => setActive(key)}>{label}</button>)}
      </nav>
      <section className="panel">
        {currentQuery.isLoading ? <LoadingState label={`Loading ${tabs.find(([key]) => key === active)?.[1].toLowerCase()}…`} /> : currentQuery.isError ? <ErrorState error={currentQuery.error} onRetry={() => currentQuery.refetch()} /> : active === 'incoming' ? (
          <DataTable
            caption="Incoming recycling trips"
            rows={incoming.data || []}
            columns={[
              { key: 'trip_id', label: 'Trip' },
              { key: 'route_code', label: 'Route' },
              { key: 'stream_name', label: 'Waste stream' },
              { key: 'plate_number', label: 'Truck plate' },
              { key: 'total_collected_kg', label: 'Collected (kg)' },
              { key: 'trip_status', label: 'Status' },
            ]}
            actions={(row) => <button className="button button-quiet" type="button" onClick={() => { setActive('incoming'); intake.reset(); setIntakeInitial({ trip_id: row.trip_id }); setIntakeOpen(true); }}>Record intake</button>}
          />
        ) : active === 'loads' ? (
          <DataTable
            caption="Scale-house intake loads"
            rows={loads.data?.items || []}
            columns={[
              { key: 'intake_load_id', label: 'Load' },
              { key: 'trip_id', label: 'Trip' },
              { key: 'center_id', label: 'Center ID' },
              { key: 'net_weight_kg', label: 'Net (kg)' },
              { key: 'accepted_weight_kg', label: 'Accepted (kg)' },
              { key: 'rejected_weight_kg', label: 'Rejected (kg)' },
              { key: 'inspection_decision', label: 'Decision' },
            ]}
          />
        ) : (
          <DataTable
            caption="Processing batches"
            rows={batches.data?.items || []}
            columns={[
              { key: 'batch_id', label: 'Batch' },
              { key: 'center_id', label: 'Center ID' },
              { key: 'inspector_id', label: 'Inspector ID' },
              { key: 'batch_status', label: 'Status' },
              { key: 'total_accepted_kg', label: 'Accepted (kg)' },
              { key: 'total_output_kg', label: 'Output (kg)' },
            ]}
            actions={(row) => <Link className="text-link" to={`/batches/${row.batch_id}`}>Open batch</Link>}
          />
        )}
      </section>
      {lastIntake && (
        <section className="panel success-panel" role="status" aria-live="polite">
          <h2>Intake recorded</h2>
          <p>Decision: <strong>{lastIntake.inspection_decision.replaceAll('_', ' ')}</strong></p>
          <p>Net {lastIntake.net_weight_kg} kg · Accepted {lastIntake.accepted_weight_kg} kg · Rejected {lastIntake.rejected_weight_kg} kg</p>
        </section>
      )}
      <FormDialog
        open={intakeOpen}
        title="Record intake load"
        fields={INTAKE_FIELDS}
        initialValues={intakeInitial}
        submitLabel="Save intake"
        isPending={intake.isPending}
        error={intake.error}
        onClose={() => { setIntakeOpen(false); setIntakeInitial({}); }}
        onSubmit={(values) => intake.mutateAsync(values)}
      />
      <FormDialog
        open={batchOpen}
        title="Create processing batch"
        fields={BATCH_FIELDS}
        submitLabel="Create batch"
        isPending={batch.isPending}
        error={batch.error}
        onClose={() => setBatchOpen(false)}
        onSubmit={(values) => batch.mutateAsync(values)}
      />
    </>
  );
}

const OUTPUT_FIELDS = [
  { name: 'material_grade', label: 'Material grade', required: true, maxLength: 30 },
  { name: 'disposition_type', label: 'Disposition', type: 'select', required: true, options: ['RECYCLED_SALE', 'COMPOSTING', 'LANDFILL_RESIDUE'] },
  { name: 'output_weight_kg', label: 'Output weight (kg)', type: 'number', required: true, min: 0, exclusiveMin: true, step: 'any' },
  { name: 'purity_pct', label: 'Purity (%)', type: 'number', min: 0, max: 100, step: 'any' },
  { name: 'sale_price_egp', label: 'Sale price (EGP)', type: 'number', min: 0, step: 'any' },
];

export function BatchDetailPage() {
  const { batchId } = useParams();
  const queryClient = useQueryClient();
  const [outputOpen, setOutputOpen] = useState(false);
  const [completeOpen, setCompleteOpen] = useState(false);
  const [pendingStatus, setPendingStatus] = useState(null);
  const detail = useQuery({
    queryKey: ['batch-detail', batchId],
    queryFn: () => get(`/batches/${batchId}`),
  });
  const outputs = useQuery({
    queryKey: ['batch-outputs', batchId],
    queryFn: () => get(`/batches/${batchId}/outputs`),
  });
  const output = useMutation({
    mutationFn: (values) => post(`/batches/${batchId}/outputs`, values),
    onSuccess: async () => {
      setOutputOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['batch-outputs', batchId] });
      await queryClient.invalidateQueries({ queryKey: ['batch-detail', batchId] });
      await queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
  });
  const status = useMutation({
    mutationFn: (batch_status) => patch(`/batches/${batchId}`, { batch_status }),
    onSuccess: async () => {
      setCompleteOpen(false);
      setPendingStatus(null);
      await queryClient.invalidateQueries({ queryKey: ['batch-detail', batchId] });
      await queryClient.invalidateQueries({ queryKey: ['batches'] });
    },
  });

  if (detail.isLoading || outputs.isLoading) return <LoadingState label="Loading batch details…" />;
  if (detail.isError) return <ErrorState error={detail.error} onRetry={() => detail.refetch()} />;
  if (outputs.isError) return <ErrorState error={outputs.error} onRetry={() => outputs.refetch()} />;
  const item = detail.data;
  const transition = item.batch_status === 'OPEN' ? 'SORTING' : item.batch_status === 'SORTING' ? 'COMPLETED' : null;

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Recycling operations</p><h1>Batch {item.batch_id}</h1><p className="page-intro">Batch lifecycle and calculated mass balance.</p></div>
        <Link className="button button-secondary" to="/recycling">Back to recycling</Link>
      </header>
      <section className="metric-grid batch-metrics">
        <article className="metric-card"><p>Batch status</p><strong className="metric-status">{item.batch_status.replaceAll('_', ' ')}</strong></article>
        <article className="metric-card"><p>Accepted intake</p><strong>{item.total_accepted_kg ?? '—'} <small>kg</small></strong></article>
        <article className="metric-card"><p>Processed output</p><strong>{item.total_output_kg ?? '—'} <small>kg</small></strong></article>
      </section>
      <section className="panel">
        <div className="section-heading"><h2>Material outputs</h2><button className="button button-primary" type="button" disabled={item.batch_status === 'COMPLETED'} onClick={() => { output.reset(); setOutputOpen(true); }}>Add output</button></div>
        <DataTable
          caption={`Material outputs for batch ${item.batch_id}`}
          rows={outputs.data || []}
          columns={[
            { key: 'output_line_no', label: 'Line' },
            { key: 'material_grade', label: 'Material grade' },
            { key: 'disposition_type', label: 'Disposition' },
            { key: 'output_weight_kg', label: 'Weight (kg)' },
            { key: 'purity_pct', label: 'Purity (%)' },
          ]}
        />
      </section>
      {transition && (
        <section className="panel action-panel">
          <div><h2>Batch lifecycle</h2><p>Completion is checked by the server against accepted intake and output totals.</p></div>
          {status.error && <p className="form-error" role="alert">{status.error.message}</p>}
          {status.isSuccess && <p className="notice" role="status">Batch status updated to {status.data?.batch_status}.</p>}
          <button
            className="button button-secondary"
            type="button"
            onClick={() => {
              status.reset();
              setPendingStatus(transition);
              setCompleteOpen(true);
            }}
          >
            Move to {transition.replaceAll('_', ' ')}
          </button>
        </section>
      )}
      <FormDialog open={outputOpen} title="Add material output" fields={OUTPUT_FIELDS} submitLabel="Save output" isPending={output.isPending} error={output.error} onClose={() => setOutputOpen(false)} onSubmit={(values) => output.mutateAsync(values)} />
      <ModalDialog open={completeOpen} title={`Move batch to ${String(pendingStatus || '').replaceAll('_', ' ')}?`} onClose={() => { setCompleteOpen(false); setPendingStatus(null); }} className="confirm-dialog">
        <p>{pendingStatus === 'COMPLETED'
          ? 'The server will reject completion if total outputs exceed accepted intake. Outputs are historical and cannot be deleted.'
          : 'This updates the batch lifecycle state on the server.'}</p>
        {status.error && <p className="form-error" role="alert">{status.error.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" autoFocus onClick={() => { setCompleteOpen(false); setPendingStatus(null); }}>Cancel</button>
          <button className="button button-primary" type="button" disabled={status.isPending} onClick={() => status.mutate(pendingStatus)}>{status.isPending ? 'Updating…' : 'Confirm status change'}</button>
        </div>
      </ModalDialog>
    </>
  );
}
