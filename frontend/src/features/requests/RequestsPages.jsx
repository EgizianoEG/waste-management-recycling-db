import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { get, patch, post } from '../../api/client.js';
import { useAuth } from '../auth/AuthProvider.jsx';
import DataTable from '../../components/DataTable.jsx';
import FormDialog from '../../components/FormDialog.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { ErrorState, LoadingState } from '../../components/States.jsx';
import ResourcePage from '../operations/ResourcePage.jsx';
import { RESOURCE_DEFINITIONS } from '../operations/resourceDefinitions.js';

const requestSchema = z.object({
  zone_id: z.coerce.number().int().positive('Choose your service zone.'),
  bin_id: z.preprocess((value) => value === '' || value === undefined ? undefined : Number(value), z.number().int().positive().optional()),
  category: z.enum(['MISSED_PICKUP', 'OVERFLOW', 'DAMAGED_BIN', 'ILLEGAL_DUMP', 'BULKY_PICKUP', 'OTHER']),
  description: z.string().max(1000).optional(),
  photo_url: z.string().max(500).optional(),
});

function localDateTime(value) {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
  }).format(date);
}

export function NewRequestPage() {
  const queryClient = useQueryClient();
  const zones = useQuery({ queryKey: ['public-zones'], queryFn: () => get('/zones') });
  const [result, setResult] = useState(null);
  const [serverError, setServerError] = useState(null);
  const { register, handleSubmit, formState: { errors, isSubmitting }, reset } = useForm({
    resolver: zodResolver(requestSchema),
  });

  async function submit(values) {
    setServerError(null);
    setResult(null);
    try {
      const saved = await post('/requests', {
        ...values,
        bin_id: values.bin_id || null,
        description: values.description || null,
        photo_url: values.photo_url || null,
      });
      setResult(saved);
      reset();
      await queryClient.invalidateQueries({ queryKey: ['citizen-requests'] });
    } catch (error) {
      setServerError(error);
    }
  }

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Citizen services</p><h1>New service request</h1><p className="page-intro">Priority and response deadline are calculated by the service.</p></div>
        <Link className="button button-secondary" to="/my-requests">My requests</Link>
      </header>
      <section className="panel form-panel">
        {zones.isLoading ? <LoadingState label="Loading service zones…" /> : zones.isError ? <ErrorState error={zones.error} onRetry={() => zones.refetch()} /> : (
          <form className="record-form" method="post" onSubmit={handleSubmit(submit)}>
            <div className="field">
              <label htmlFor="request-category">Category</label>
              <select id="request-category" required defaultValue="" {...register('category')} aria-invalid={Boolean(errors.category)} aria-describedby={errors.category ? 'request-category-error' : undefined}>
                <option value="" disabled>Choose a request category</option>
                <option value="MISSED_PICKUP">Missed pickup</option>
                <option value="OVERFLOW">Overflowing bin</option>
                <option value="DAMAGED_BIN">Damaged bin</option>
                <option value="ILLEGAL_DUMP">Illegal dumping</option>
                <option value="BULKY_PICKUP">Bulky pickup</option>
                <option value="OTHER">Other</option>
              </select>
              {errors.category && <p className="field-error" id="request-category-error">{errors.category.message}</p>}
            </div>
            <div className="field">
              <label htmlFor="request-zone">Zone</label>
              <select id="request-zone" required defaultValue="" {...register('zone_id')} aria-invalid={Boolean(errors.zone_id)} aria-describedby={errors.zone_id ? 'request-zone-error' : undefined}>
                <option value="" disabled>Choose your zone</option>
                {(zones.data?.items || []).map((zone) => <option key={zone.zone_id} value={zone.zone_id}>{zone.name} ({zone.code})</option>)}
              </select>
              {errors.zone_id && <p className="field-error" id="request-zone-error">{errors.zone_id.message}</p>}
            </div>
            <div className="field">
              <label htmlFor="request-bin">Bin ID <span className="optional-label">(optional)</span></label>
              <p className="field-hint" id="request-bin-hint">Use the numeric ID if known. Citizens cannot browse the staff bin list.</p>
              <input id="request-bin" type="number" min="1" step="1" inputMode="numeric" {...register('bin_id')} aria-describedby={`request-bin-hint${errors.bin_id ? ' request-bin-error' : ''}`} aria-invalid={Boolean(errors.bin_id)} />
              {errors.bin_id && <p className="field-error" id="request-bin-error">{errors.bin_id.message}</p>}
            </div>
            <div className="field">
              <label htmlFor="request-description">Description <span className="optional-label">(optional)</span></label>
              <textarea id="request-description" rows={4} maxLength={1000} {...register('description')} />
            </div>
            <div className="field">
              <label htmlFor="request-photo">Photo URL <span className="optional-label">(optional)</span></label>
              <input id="request-photo" type="url" autoCapitalize="none" spellCheck="false" maxLength={500} {...register('photo_url')} />
            </div>
            {serverError && <p className="form-error" role="alert">{serverError.message}</p>}
            <button className="button button-primary" type="submit" disabled={isSubmitting}>{isSubmitting ? 'Submitting…' : 'Submit request'}</button>
          </form>
        )}
      </section>
      {result && (
        <section className="panel success-panel" role="status" aria-live="polite">
          <h2>Request submitted</h2>
          <p><strong>{result.request_code}</strong> · {result.priority.replaceAll('_', ' ')}</p>
          <p>Response deadline: {localDateTime(result.sla_due_at)}</p>
          <Link className="text-link" to={`/requests/${result.request_id}`}>View request history</Link>
        </section>
      )}
    </>
  );
}

export function MyRequestsPage() {
  const query = useQuery({
    queryKey: ['citizen-requests'],
    queryFn: () => get('/requests', { limit: 50, offset: 0 }),
  });
  if (query.isLoading) return <LoadingState label="Loading your requests…" />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;
  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Citizen services</p><h1>My requests</h1><p className="page-intro">A request’s status and SLA information come from the service API.</p></div>
        <Link className="button button-primary" to="/new-request">Submit a request</Link>
      </header>
      <section className="panel">
        <div className="table-toolbar"><p>{query.data?.total ?? 0} requests</p></div>
        <DataTable
          caption="Your service requests"
          rows={query.data?.items || []}
          columns={[
            { key: 'request_code', label: 'Request' },
            { key: 'category', label: 'Category' },
            { key: 'priority', label: 'Priority' },
            { key: 'status', label: 'Status' },
            { key: 'sla_due_at', label: 'SLA due', render: (value) => localDateTime(value) },
            { key: 'is_escalated', label: 'Escalated' },
          ]}
          actions={(row) => <Link className="text-link" to={`/requests/${row.request_id}`}>View history</Link>}
        />
      </section>
    </>
  );
}

export function RequestDetailPage() {
  const { requestId } = useParams();
  const { user } = useAuth();
  const request = useQuery({
    queryKey: ['request-detail', requestId],
    queryFn: () => get(`/requests/${requestId}`),
  });
  const history = useQuery({
    queryKey: ['request-history', requestId],
    queryFn: () => get(`/requests/${requestId}/history`),
  });

  if (request.isLoading || history.isLoading) return <LoadingState label="Loading request details…" />;
  if (request.isError) return <ErrorState error={request.error} onRetry={() => request.refetch()} />;
  if (history.isError) return <ErrorState error={history.error} onRetry={() => history.refetch()} />;

  const item = request.data;
  const backTo = user.role_code === 'APP_CITIZEN' ? '/my-requests' : '/requests';
  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Service request</p><h1>{item.request_code}</h1><p className="page-intro">{item.category.replaceAll('_', ' ')} · {item.status.replaceAll('_', ' ')}</p></div>
        <Link className="button button-secondary" to={backTo}>Back to requests</Link>
      </header>
      <section className="detail-grid">
        <article className="panel"><h2>Request details</h2><dl className="detail-list">
          <div><dt>Priority</dt><dd>{item.priority.replaceAll('_', ' ')}</dd></div>
          <div><dt>Submitted</dt><dd>{localDateTime(item.submitted_at)}</dd></div>
          <div><dt>SLA due</dt><dd>{localDateTime(item.sla_due_at)}</dd></div>
          <div><dt>Escalated</dt><dd>{item.is_escalated ? 'Yes' : 'No'}</dd></div>
          {item.description && <div><dt>Description</dt><dd>{item.description}</dd></div>}
          {item.resolution_notes && <div><dt>Resolution notes</dt><dd>{item.resolution_notes}</dd></div>}
        </dl></article>
        <article className="panel"><h2>Status history</h2>
          {history.data?.length ? <ol className="timeline">{history.data.map((entry) => (
            <li key={`${entry.history_seq_no}-${entry.changed_at}`}>
              <strong>{entry.status_to.replaceAll('_', ' ')}</strong>
              {entry.status_from && <span> from {entry.status_from.replaceAll('_', ' ')}</span>}
              <time dateTime={entry.changed_at}>{localDateTime(entry.changed_at)}</time>
              {entry.note && <p>{entry.note}</p>}
            </li>
          ))}</ol> : <p>No status changes are recorded yet.</p>}
        </article>
      </section>
    </>
  );
}

export function RequestQueuePage() {
  const queryClient = useQueryClient();
  const [escalateOpen, setEscalateOpen] = useState(false);
  function closeEscalation() {
    setEscalateOpen(false);
    escalation.reset();
  }
  const escalation = useMutation({
    mutationFn: () => post('/maintenance/escalate-overdue-requests', {}),
    onSuccess: async () => {
      setEscalateOpen(false);
      await queryClient.invalidateQueries({ queryKey: ['resource', '/requests'] });
    },
  });
  const definition = useMemo(() => RESOURCE_DEFINITIONS.requests, []);
  return (
    <>
      <div className="queue-action">
        <p>Escalation uses the persisted SLA deadline and server procedure.</p>
        <button className="button button-secondary" type="button" onClick={() => { escalation.reset(); setEscalateOpen(true); }}>Escalate overdue</button>
      </div>
      {escalation.isSuccess && <p className="notice" role="status">{escalation.data?.escalated_request_count ?? 0} requests escalated.</p>}
      <ResourcePage definition={definition} />
      <ModalDialog
        open={escalateOpen}
        title="Escalate overdue requests?"
        onClose={closeEscalation}
        className="confirm-dialog"
      >
        <p>The server procedure will flag overdue open requests using their persisted SLA deadlines.</p>
        {escalation.error && <p className="form-error" role="alert">{escalation.error.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" autoFocus onClick={closeEscalation}>Cancel</button>
          <button className="button button-primary" type="button" disabled={escalation.isPending} onClick={() => escalation.mutate()}>
            {escalation.isPending ? 'Running…' : 'Run SLA check'}
          </button>
        </div>
      </ModalDialog>
    </>
  );
}
