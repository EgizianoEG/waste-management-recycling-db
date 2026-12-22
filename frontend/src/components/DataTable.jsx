import { EmptyState } from './States.jsx';

function formatValue(value) {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'boolean') return value ? 'Yes' : 'No';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

function formatCell(value, key) {
  if (value === null || value === undefined || value === '') return '—';
  if (/(^|_)at$/.test(key) && typeof value === 'string') {
    const date = new Date(value);
    if (!Number.isNaN(date.getTime())) {
      return new Intl.DateTimeFormat(undefined, {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: 'numeric',
        minute: '2-digit',
        timeZoneName: 'short',
      }).format(date);
    }
  }
  if (/(^|_)date$/.test(key) || key === 'trip_date') {
    const date = new Date(`${value}T00:00:00Z`);
    if (!Number.isNaN(date.getTime())) {
      return new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeZone: 'UTC' }).format(date);
    }
  }
  if (/(^|_)time$/.test(key) && typeof value === 'string') return value.slice(0, 5);
  return formatValue(value);
}

export default function DataTable({ caption, columns, rows, actions }) {
  if (!rows?.length) {
    return <EmptyState detail="Try changing the filters, or add a record if your role allows it." />;
  }

  return (
    <div className="table-region" role="region" aria-label={caption} tabIndex="0">
      <table className="data-table">
        <caption>{caption}</caption>
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column.key} scope="col">{column.label}</th>
            ))}
            {actions && <th scope="col">Actions</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={row.id ?? row.request_id ?? row.trip_id ?? row.bin_id ?? row.truck_id ?? row.route_id ?? row.batch_id ?? row.intake_load_id ?? row.zone_id ?? row.waste_code_id ?? row.waste_stream_id ?? row.center_id ?? row.audit_log_id ?? row.code ?? row.name ?? index}>
              {columns.map((column) => (
                <td key={column.key} data-label={column.label}>
                  {column.render
                    ? column.render(row[column.key], row)
                    : column.key === 'plate_number'
                      ? <bdi dir="auto">{formatCell(row[column.key], column.key)}</bdi>
                      : formatCell(row[column.key], column.key)}
                </td>
              ))}
              {actions && <td className="row-actions" data-label="Actions">{actions(row)}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
