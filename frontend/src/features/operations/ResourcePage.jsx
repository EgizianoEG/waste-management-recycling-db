import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { get, patch, post, remove } from '../../api/client.js';
import { invalidateAppData } from '../../api/queryInvalidation.js';
import { useAuth } from '../auth/AuthProvider.jsx';
import DataTable from '../../components/DataTable.jsx';
import FormDialog from '../../components/FormDialog.jsx';
import ModalDialog from '../../components/ModalDialog.jsx';
import { EmptyState, ErrorState, LoadingState } from '../../components/States.jsx';

const PAGE_SIZE = 20;

function StatusBadge({ value }) {
  const state = String(value || 'UNKNOWN').toUpperCase();
  let tone = 'neutral';
  if (['ACTIVE', 'COLLECTED', 'COMPLETED', 'RESOLVED', 'ACCEPTED'].includes(state)) tone = 'positive';
  else if (['SCHEDULED', 'ASSIGNED', 'IN_PROGRESS', 'SORTING', 'ALERT_FULL', 'P2_HIGH'].includes(state)) tone = 'informational';
  else if (['MAINTENANCE', 'ON_HOLD', 'P3_STANDARD', 'P4_LOW'].includes(state)) tone = 'warning';
  else if (['OVERFLOWING', 'MISSED', 'CANCELLED', 'FULL_REJECT', 'P1_URGENT'].includes(state)) tone = 'danger';
  return <span className={`status-badge status-${tone}`}>{state.replaceAll('_', ' ')}</span>;
}

function ConfirmDeleteDialog({ open, title, description, pending, error, onConfirm, onClose }) {
  return (
    <ModalDialog open={open} title={title} onClose={onClose} className="confirm-dialog">
      <p>{description}</p>
      {error && <p className="form-error" role="alert">{error.message}</p>}
      <div className="form-actions">
        <button autoFocus className="button button-secondary" type="button" onClick={onClose}>Cancel</button>
        <button className="button button-danger" type="button" onClick={onConfirm} disabled={pending}>
          {pending ? 'Removing…' : 'Confirm removal'}
        </button>
      </div>
    </ModalDialog>
  );
}

export default function ResourcePage({ definition, inline = false }) {
  const { user } = useAuth();
  const canWrite = definition.writeRoles?.includes(user?.role_code) || false;
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState({});
  const [offset, setOffset] = useState(0);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [pendingStatusChange, setPendingStatusChange] = useState(null);
  const [confirmStatusOpen, setConfirmStatusOpen] = useState(false);
  const endpoint = definition.endpoint;
  const query = useQuery({
    queryKey: ['resource', endpoint, filters, offset],
    queryFn: () => get(endpoint, { ...filters, limit: PAGE_SIZE, offset }),
  });
  const rows = Array.isArray(query.data) ? query.data : query.data?.items || [];
  const total = Array.isArray(query.data) ? rows.length : query.data?.total || 0;
  const saveMutation = useMutation({
    mutationFn: ({ values, editingRow }) => editingRow
      ? patch(`${endpoint}/${editingRow[definition.idKey]}`, values)
      : post(endpoint, values),
    onSuccess: async () => {
      setFormOpen(false);
      setConfirmStatusOpen(false);
      setPendingStatusChange(null);
      setEditing(null);
      await invalidateAppData(queryClient);
    },
  });
  const deleteMutation = useMutation({
    mutationFn: (rowToDelete) => remove(`${endpoint}/${rowToDelete[definition.idKey]}`),
    onSuccess: async () => {
      setDeleting(null);
      if (offset > 0 && rows.length <= 1) {
        setOffset(Math.max(0, offset - PAGE_SIZE));
      }
      await invalidateAppData(queryClient);
    },
  });

  const columns = useMemo(() => definition.columns.map((column) => ({
    ...column,
    render: column.status ? (value) => <StatusBadge value={value} /> : column.render,
  })), [definition.columns]);

  function openCreate() {
    saveMutation.reset();
    setEditing(null);
    setFormOpen(true);
  }

  function openEdit(row) {
    saveMutation.reset();
    setEditing(row);
    setFormOpen(true);
  }

  async function handleSave(values) {
    const statusField = editing && ['status', 'trip_status'].find((field) => (
      values[field] !== undefined && String(values[field]) !== String(editing[field])
    ));
    if (statusField) {
      setPendingStatusChange({ values, field: statusField, previous: editing[statusField] });
      setFormOpen(false);
      setConfirmStatusOpen(true);
      return;
    }
    await saveMutation.mutateAsync({ values, editingRow: editing });
  }

  async function handleDelete() {
    if (!deleting) return;
    await deleteMutation.mutateAsync(deleting);
  }

  const recordLabel = deleting
    ? deleting[definition.columns[0]?.key] ?? deleting[definition.idKey]
    : '';

  return (
    <section className={inline ? 'resource-inline' : 'page'}>
      {!inline && (
        <header className="page-header">
          <div>
            <p className="eyebrow">Operations</p>
            <h1>{definition.title}</h1>
            {definition.description && <p className="page-intro">{definition.description}</p>}
          </div>
          {canWrite && definition.createFields && (
            <button className="button button-primary" type="button" onClick={openCreate}>{definition.createLabel || 'Add record'}</button>
          )}
        </header>
      )}
      {inline && canWrite && definition.createFields && (
        <div className="inline-heading">
          <p>{definition.description}</p>
          <button className="button button-primary" type="button" onClick={openCreate}>{definition.createLabel || 'Add record'}</button>
        </div>
      )}

      {definition.filters?.length > 0 && (
        <search className="filter-panel panel">
          <form className="filter-form" method="get" onSubmit={(event) => {
            event.preventDefault();
            const data = new FormData(event.currentTarget);
            const next = Object.fromEntries(definition.filters.map(({ name }) => [name, data.get(name)]).filter(([, value]) => value));
            setOffset(0);
            setFilters(next);
          }}>
            {definition.filters.map((filter) => (
              <div className="field filter-field" key={filter.name}>
                <label htmlFor={`filter-${endpoint}-${filter.name}`}>{filter.label}</label>
                {filter.options ? (
                  <select id={`filter-${endpoint}-${filter.name}`} name={filter.name} defaultValue={filters[filter.name] || ''}>
                    <option value="">All</option>
                    {filter.options.map((option) => <option key={option} value={option}>{option.replaceAll('_', ' ')}</option>)}
                  </select>
                ) : (
                  <input id={`filter-${endpoint}-${filter.name}`} name={filter.name} type={filter.type || 'text'} defaultValue={filters[filter.name] || ''} min={filter.type === 'number' ? 1 : undefined} />
                )}
              </div>
            ))}
            <button className="button button-secondary" type="submit">Apply filters</button>
            {Object.keys(filters).length > 0 && (
              <button className="button button-quiet" type="button" onClick={() => { setFilters({}); setOffset(0); }}>Clear</button>
            )}
          </form>
        </search>
      )}

      <section className="panel data-panel" aria-label={`${definition.title} records`}>
        <div className="table-toolbar">
          <p>
            {query.isLoading
              ? 'Loading records…'
              : `${total} ${total === 1 ? 'record' : 'records'}${query.isFetching ? ' · Refreshing…' : ''}`}
          </p>
        </div>
        {query.isLoading ? <LoadingState label={`Loading ${definition.title.toLowerCase()}…`} /> : query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : rows.length ? (
          <DataTable
            caption={`${definition.title} records`}
            rows={rows}
            columns={columns}
            actions={definition.detailPath || canWrite || definition.relations ? (row) => (
              <div className="row-action-list">
                {definition.detailPath && <Link className="text-link" to={definition.detailPath(row)}>Open</Link>}
                {canWrite && definition.editFields && <button className="button button-quiet" type="button" onClick={() => openEdit(row)}>Edit</button>}
                {canWrite && definition.relations && <Link className="text-link" to={`/relations/${definition.relations.kind}/${row[definition.idKey]}`}>{definition.relations.label}</Link>}
                {canWrite && definition.deleteDescription && <button className="button button-quiet danger-link" type="button" onClick={() => { deleteMutation.reset(); setDeleting(row); }}>Delete</button>}
              </div>
            ) : undefined}
          />
        ) : <EmptyState title={`No ${definition.title.toLowerCase()} found`} detail="Try changing the filters, or add a record if your role allows it." />}
        {query.data?.items && total > PAGE_SIZE && (
          <nav className="pagination" aria-label={`${definition.title} pages`}>
            <button className="button button-secondary" type="button" onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))} disabled={offset === 0}>Previous</button>
            <span>Showing {offset + 1}–{Math.min(offset + PAGE_SIZE, total)} of {total}</span>
            <button className="button button-secondary" type="button" onClick={() => setOffset(offset + PAGE_SIZE)} disabled={offset + PAGE_SIZE >= total}>Next</button>
          </nav>
        )}
      </section>

      {canWrite && (definition.createFields || definition.editFields) && (
        <FormDialog
          open={formOpen}
          title={editing ? `Edit ${definition.title.toLowerCase()}` : definition.createLabel || `Add ${definition.title.toLowerCase()}`}
          fields={editing ? (definition.editFields || definition.createFields || []) : (definition.createFields || definition.editFields || [])}
          initialValues={pendingStatusChange?.values || editing || {}}
          submitLabel={editing ? 'Save changes' : definition.createLabel || 'Create record'}
          isPending={saveMutation.isPending}
          error={saveMutation.error}
          onClose={() => { setFormOpen(false); setEditing(null); setPendingStatusChange(null); saveMutation.reset(); }}
          onSubmit={handleSave}
        />
      )}

      {canWrite && definition.deleteDescription && (
        <ConfirmDeleteDialog
          open={Boolean(deleting)}
          title={definition.deleteMode === 'hard'
            ? `Permanently delete ${definition.title.toLowerCase()} ${recordLabel}?`
            : `Delete ${definition.title.toLowerCase()} ${recordLabel}?`}
          description={definition.deleteDescription}
          pending={deleteMutation.isPending}
          error={deleteMutation.error}
          onClose={() => { setDeleting(null); deleteMutation.reset(); }}
          onConfirm={handleDelete}
        />
      )}
      {canWrite && (
        <ModalDialog
          open={confirmStatusOpen}
          title="Confirm status change"
          onClose={() => {
            setConfirmStatusOpen(false);
            setFormOpen(true);
          }}
          className="confirm-dialog"
        >
          <p>Change {definition.title.toLowerCase()} {editing?.[definition.columns[0]?.key] ?? editing?.[definition.idKey]} from {String(pendingStatusChange?.previous || '').replaceAll('_', ' ')} to {String(pendingStatusChange?.values?.[pendingStatusChange?.field] || '').replaceAll('_', ' ')}?</p>
          {saveMutation.error && <p className="form-error" role="alert">{saveMutation.error.message}</p>}
          <div className="form-actions">
            <button className="button button-secondary" type="button" autoFocus onClick={() => {
              setConfirmStatusOpen(false);
              setFormOpen(true);
            }}>Review details</button>
            <button className="button button-primary" type="button" disabled={saveMutation.isPending} onClick={() => saveMutation.mutate({ values: pendingStatusChange.values, editingRow: editing })}>
              {saveMutation.isPending ? 'Saving…' : 'Confirm change'}
            </button>
          </div>
        </ModalDialog>
      )}
    </section>
  );
}
