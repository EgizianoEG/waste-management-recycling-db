import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { get, patch, post } from '../../api/client.js';
import DataTable from '../../components/DataTable.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { ErrorState, LoadingState } from '../../components/States.jsx';
import { useAuth } from '../auth/AuthProvider.jsx';

const pickupSchema = z.object({
  outcome: z.enum(['COLLECTED', 'SKIPPED_LOW_FILL', 'BLOCKED', 'NOT_OUT', 'MISSED']),
  pre_fill_pct: z.preprocess((value) => value === '' || value === undefined ? undefined : Number(value), z.number().min(0).max(100).optional()),
  lifted_weight_kg: z.preprocess((value) => value === '' || value === undefined ? undefined : Number(value), z.number().min(0).optional()),
  exception_reason: z.string().max(200).optional(),
  proof_photo_url: z.string().max(500).optional(),
}).superRefine((values, context) => {
  if (['BLOCKED', 'NOT_OUT', 'MISSED'].includes(values.outcome)) {
    if (!values.exception_reason?.trim()) {
      context.addIssue({ code: z.ZodIssueCode.custom, path: ['exception_reason'], message: 'Enter a reason for this exception.' });
    }
    if (!values.proof_photo_url?.trim()) {
      context.addIssue({ code: z.ZodIssueCode.custom, path: ['proof_photo_url'], message: 'Enter a proof photo URL for this exception.' });
    }
  }
});

const tripStatusSchema = z.object({
  trip_status: z.enum(['SCHEDULED', 'IN_PROGRESS', 'COMPLETED', 'ABORTED', 'DISRUPTED']),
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

function PickupDialog({ stop, onClose, onSaved }) {
  const queryClient = useQueryClient();
  const [serverError, setServerError] = useState(null);
  const [reviewValues, setReviewValues] = useState(null);
  const [saving, setSaving] = useState(false);
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm({
    resolver: zodResolver(pickupSchema),
    defaultValues: { outcome: 'COLLECTED' },
  });
  const outcome = watch('outcome');
  const needsProof = ['BLOCKED', 'NOT_OUT', 'MISSED'].includes(outcome);

  function review(values) {
    setServerError(null);
    setReviewValues(values);
  }

  async function savePickup() {
    setServerError(null);
    setSaving(true);
    const values = reviewValues;
    const payload = {
      bin_id: stop.bin_id,
      pickup_sequence: stop.stop_sequence,
      outcome: values.outcome,
      pre_fill_pct: values.pre_fill_pct,
      lifted_weight_kg: values.lifted_weight_kg,
      exception_reason: values.exception_reason || null,
      proof_photo_url: values.proof_photo_url || null,
    };
    Object.keys(payload).forEach((key) => payload[key] === undefined && delete payload[key]);
    try {
      const saved = await post(`/trips/${stop.trip_id}/pickups`, payload);
      await queryClient.invalidateQueries({ queryKey: ['driver-assigned-stops'] });
      await queryClient.invalidateQueries({ queryKey: ['trip-pickups', String(stop.trip_id)] });
      await queryClient.invalidateQueries({ queryKey: ['trip-detail', String(stop.trip_id)] });
      onSaved(saved);
      onClose();
    } catch (error) {
      setServerError(error);
    } finally {
      setSaving(false);
    }
  }

  return (
    <ModalDialog open title={`Record pickup · ${stop.bin_code}`} onClose={onClose} className="form-dialog">
      <p className="page-intro">Trip {stop.trip_id} · Stop {stop.stop_sequence} · Current fill {stop.current_fill_pct}%</p>
      {reviewValues ? (
        <section className="pickup-review" aria-labelledby="pickup-review-title">
          <h3 id="pickup-review-title">Review pickup</h3>
          <dl className="detail-list">
            <div><dt>Bin</dt><dd>{stop.bin_code}</dd></div>
            <div><dt>Outcome</dt><dd>{reviewValues.outcome.replaceAll('_', ' ')}</dd></div>
            <div><dt>Fill before pickup</dt><dd>{reviewValues.pre_fill_pct ?? 'Not provided'}{reviewValues.pre_fill_pct !== undefined ? '%' : ''}</dd></div>
            <div><dt>Lifted weight</dt><dd>{reviewValues.lifted_weight_kg ?? 'Not provided'}{reviewValues.lifted_weight_kg !== undefined ? ' kg' : ''}</dd></div>
            {reviewValues.exception_reason && <div><dt>Exception reason</dt><dd>{reviewValues.exception_reason}</dd></div>}
            {reviewValues.proof_photo_url && <div><dt>Proof photo URL</dt><dd><bdi>{reviewValues.proof_photo_url}</bdi></dd></div>}
          </dl>
          {serverError && <p className="form-error" role="alert">{serverError.message}</p>}
          <div className="form-actions">
            <button className="button button-secondary" type="button" onClick={() => { setServerError(null); setReviewValues(null); }}>Edit details</button>
            <button className="button button-primary" type="button" disabled={saving} onClick={savePickup}>{saving ? 'Saving pickup…' : 'Confirm and save'}</button>
          </div>
        </section>
      ) : <form className="record-form" method="post" onSubmit={handleSubmit(review)}>
        <div className="field">
          <label htmlFor="pickup-outcome">Outcome</label>
          <select id="pickup-outcome" required {...register('outcome')}>
            <option value="COLLECTED">Collected</option>
            <option value="SKIPPED_LOW_FILL">Skipped: low fill</option>
            <option value="BLOCKED">Blocked</option>
            <option value="NOT_OUT">Bin not out</option>
            <option value="MISSED">Missed</option>
          </select>
        </div>
        <div className="field">
          <label htmlFor="pickup-fill">Fill before pickup (%) <span className="optional-label">(optional)</span></label>
          <input id="pickup-fill" type="number" min="0" max="100" step="any" inputMode="decimal" {...register('pre_fill_pct')} aria-invalid={Boolean(errors.pre_fill_pct)} aria-describedby={errors.pre_fill_pct ? 'pickup-fill-error' : undefined} />
          {errors.pre_fill_pct && <p className="field-error" id="pickup-fill-error">{errors.pre_fill_pct.message}</p>}
        </div>
        <div className="field">
          <label htmlFor="pickup-weight">Lifted weight (kg) <span className="optional-label">(optional)</span></label>
          <input id="pickup-weight" type="number" min="0" step="any" inputMode="decimal" {...register('lifted_weight_kg')} aria-invalid={Boolean(errors.lifted_weight_kg)} aria-describedby={errors.lifted_weight_kg ? 'pickup-weight-error' : undefined} />
          {errors.lifted_weight_kg && <p className="field-error" id="pickup-weight-error">{errors.lifted_weight_kg.message}</p>}
        </div>
        {needsProof && (
          <>
            <div className="field">
              <label htmlFor="pickup-reason">Exception reason</label>
              <textarea id="pickup-reason" rows={3} maxLength={200} required {...register('exception_reason')} aria-invalid={Boolean(errors.exception_reason)} aria-describedby={errors.exception_reason ? 'pickup-reason-error' : undefined} />
              {errors.exception_reason && <p className="field-error" id="pickup-reason-error">{errors.exception_reason.message}</p>}
            </div>
            <div className="field">
              <label htmlFor="pickup-photo">Proof photo URL</label>
              <input id="pickup-photo" type="url" maxLength={500} autoCapitalize="none" spellCheck="false" required {...register('proof_photo_url')} aria-invalid={Boolean(errors.proof_photo_url)} aria-describedby={errors.proof_photo_url ? 'pickup-photo-error' : undefined} />
              {errors.proof_photo_url && <p className="field-error" id="pickup-photo-error">{errors.proof_photo_url.message}</p>}
            </div>
          </>
        )}
        {serverError && <p className="form-error" role="alert">{serverError.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" onClick={onClose}>Cancel</button>
          <button className="button button-primary" type="submit" disabled={isSubmitting}>Review pickup</button>
        </div>
      </form>}
    </ModalDialog>
  );
}

export function MyStopsPage() {
  const [selectedStop, setSelectedStop] = useState(null);
  const [savedMessage, setSavedMessage] = useState(null);
  const stops = useQuery({
    queryKey: ['driver-assigned-stops'],
    queryFn: () => get('/trips/driver/assigned-stops'),
  });
  if (stops.isLoading) return <LoadingState label="Loading your assigned stops…" />;
  if (stops.isError) return <ErrorState error={stops.error} onRetry={() => stops.refetch()} />;
  const items = stops.data || [];

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Driver workspace</p><h1>Assigned stops</h1><p className="page-intro">The API returns stops in route order. Record each outcome against its assigned trip.</p></div>
      </header>
      {items.length ? (
        <ol className="driver-stop-list">
          {items.map((stop) => (
            <li className="panel driver-stop" key={`${stop.trip_id}-${stop.bin_id}`}>
              <div className="stop-sequence" aria-label={`Stop ${stop.stop_sequence}`}>{stop.stop_sequence}</div>
              <div className="stop-main">
                <div className="section-heading"><h2>{stop.bin_code}</h2><span className="status-badge status-informational">{stop.bin_status.replaceAll('_', ' ')}</span></div>
                <p>{stop.route_name} · Trip {stop.trip_id}</p>
                <p>{stop.current_fill_pct}% full · {stop.arm_side === 'L' ? 'Left' : 'Right'} arm</p>
              </div>
              <button className="button button-primary" type="button" onClick={() => { setSavedMessage(null); setSelectedStop(stop); }}>Record pickup</button>
            </li>
          ))}
        </ol>
      ) : <section className="panel state-panel"><h2>No assigned stops</h2><p>When a trip is assigned to you, its ordered stops will appear here.</p></section>}
      {savedMessage && <p className="notice" role="status">{savedMessage}</p>}
      {selectedStop && <PickupDialog stop={selectedStop} onSaved={(saved) => setSavedMessage(`${saved.outcome.replaceAll('_', ' ')} saved for ${selectedStop.bin_code}.`)} onClose={() => setSelectedStop(null)} />}
    </>
  );
}

export function TripDetailPage() {
  const { tripId } = useParams();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const trip = useQuery({
    queryKey: ['trip-detail', tripId],
    queryFn: () => get(`/trips/${tripId}`),
  });
  const pickups = useQuery({
    queryKey: ['trip-pickups', tripId],
    queryFn: () => get(`/trips/${tripId}/pickups`),
  });
  const statusMutation = useMutation({
    mutationFn: (values) => patch(`/trips/${tripId}`, values),
    onSuccess: async () => {
      setStatusToConfirm(null);
      await queryClient.invalidateQueries({ queryKey: ['trip-detail', tripId] });
      await queryClient.invalidateQueries({ queryKey: ['resource', '/trips'] });
      await queryClient.invalidateQueries({ queryKey: ['driver-assigned-stops'] });
    },
  });
  const { register, handleSubmit, reset, formState: { isSubmitting } } = useForm({
    resolver: zodResolver(tripStatusSchema),
  });
  const [statusToConfirm, setStatusToConfirm] = useState(null);
  useEffect(() => {
    if (trip.data) reset({ trip_status: trip.data.trip_status });
  }, [trip.data, reset]);

  if (trip.isLoading || pickups.isLoading) return <LoadingState label="Loading trip details…" />;
  if (trip.isError) return <ErrorState error={trip.error} onRetry={() => trip.refetch()} />;
  if (pickups.isError) return <ErrorState error={pickups.error} onRetry={() => pickups.refetch()} />;
  const item = trip.data;
  const returnTo = user.role_code === 'APP_DRIVER' ? '/my-stops' : '/trips';

  function updateStatus(values) {
    statusMutation.reset();
    if (values.trip_status !== trip.data.trip_status) setStatusToConfirm(values.trip_status);
  }

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Collection trip</p><h1>Trip {item.trip_id}</h1><p className="page-intro">{item.trip_status.replaceAll('_', ' ')} · {item.trip_date}</p></div>
        <Link className="button button-secondary" to={returnTo}>Back to trips</Link>
      </header>
      <section className="detail-grid">
        <article className="panel">
          <h2>Trip details</h2>
          <dl className="detail-list">
            <div><dt>Route ID</dt><dd>{item.route_id}</dd></div>
            <div><dt>Truck ID</dt><dd>{item.truck_id}</dd></div>
            <div><dt>Driver ID</dt><dd>{item.driver_id}</dd></div>
            <div><dt>Schedule ID</dt><dd>{item.schedule_id ?? 'Recovery trip'}</dd></div>
            <div><dt>Started</dt><dd>{localDateTime(item.started_at)}</dd></div>
            <div><dt>Completed</dt><dd>{localDateTime(item.completed_at)}</dd></div>
            <div><dt>Collected</dt><dd>{item.total_collected_kg ?? '—'} kg</dd></div>
          </dl>
          <form className="inline-status-form" method="post" onSubmit={handleSubmit(updateStatus)}>
            <div className="field"><label htmlFor="trip-status">Update trip status</label><select id="trip-status" defaultValue={item.trip_status} {...register('trip_status')}><option value="SCHEDULED">Scheduled</option><option value="IN_PROGRESS">In progress</option><option value="COMPLETED">Completed</option><option value="ABORTED">Aborted</option><option value="DISRUPTED">Disrupted</option></select></div>
            {statusMutation.isSuccess && <p className="notice" role="status">Trip status updated.</p>}
            <button className="button button-primary" type="submit" disabled={isSubmitting || statusMutation.isPending}>Review status change</button>
          </form>
        </article>
        <article className="panel">
          <div className="section-heading"><h2>Pickup history</h2><span>{pickups.data?.length || 0} records</span></div>
          <DataTable
            caption={`Pickup records for trip ${item.trip_id}`}
            rows={pickups.data || []}
            columns={[
              { key: 'pickup_sequence', label: 'Sequence' },
              { key: 'bin_id', label: 'Bin ID' },
              { key: 'outcome', label: 'Outcome' },
              { key: 'pre_fill_pct', label: 'Fill (%)' },
              { key: 'lifted_weight_kg', label: 'Weight (kg)' },
              { key: 'picked_at', label: 'Recorded at', render: (value) => localDateTime(value) },
            ]}
          />
        </article>
      </section>
      <ModalDialog open={Boolean(statusToConfirm)} title="Confirm trip status change" onClose={() => setStatusToConfirm(null)} className="confirm-dialog">
        <p>Change trip {item.trip_id} from {item.trip_status.replaceAll('_', ' ')} to {String(statusToConfirm || '').replaceAll('_', ' ')}?</p>
        {statusMutation.error && <p className="form-error" role="alert">{statusMutation.error.message}</p>}
        <div className="form-actions">
          <button className="button button-secondary" type="button" autoFocus onClick={() => setStatusToConfirm(null)}>Cancel</button>
          <button className="button button-primary" type="button" disabled={statusMutation.isPending} onClick={() => statusMutation.mutate({ trip_status: statusToConfirm })}>{statusMutation.isPending ? 'Updating…' : 'Confirm change'}</button>
        </div>
      </ModalDialog>
    </>
  );
}
