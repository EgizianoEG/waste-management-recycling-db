import { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { get } from '../../api/client.js';
import DataTable from '../../components/DataTable.jsx';
import { EmptyState, ErrorState, LoadingState } from '../../components/States.jsx';

function formatCell(value) {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

export default function ReportsPage() {
  const [selectedId, setSelectedId] = useState('');
  const catalog = useQuery({
    queryKey: ['report-catalog'],
    queryFn: () => get('/reports'),
  });
  const report = useQuery({
    queryKey: ['report-result', selectedId],
    queryFn: () => get(`/reports/${encodeURIComponent(selectedId)}`),
    enabled: Boolean(selectedId),
  });
  const columns = useMemo(() => (report.data?.columns || []).map((name) => ({
    key: name,
    label: name.replaceAll('_', ' '),
    render: (value) => formatCell(value),
  })), [report.data?.columns]);

  return (
    <>
      <header className="page-header">
        <div><p className="eyebrow">Environmental planning · R#4</p><h1>Analytical reports</h1><p className="page-intro">Run the fixed report catalog and review the exact columns and rows returned by the backend.</p></div>
      </header>
      {catalog.isLoading ? <LoadingState label="Loading report catalog…" /> : catalog.isError ? <ErrorState error={catalog.error} onRetry={() => catalog.refetch()} /> : (
        <section className="report-layout">
          <nav className="panel report-list" aria-label="Available analytical reports">
            <h2>Report catalog</h2>
            <ul>
              {(catalog.data || []).map((item) => (
                <li key={item.report_id}>
                  <button
                    type="button"
                    className={`report-choice${selectedId === item.report_id ? ' report-choice-active' : ''}`}
                    aria-pressed={selectedId === item.report_id}
                    onClick={() => setSelectedId(item.report_id)}
                  >
                    <strong>{item.report_id}</strong>
                    <span>{item.title}</span>
                  </button>
                </li>
              ))}
            </ul>
          </nav>
          <section className="panel report-output" aria-live="polite">
            {!selectedId ? (
              <EmptyState title="Choose a report" detail="Select a catalog entry to run it against the reporting API." />
            ) : report.isLoading ? (
              <LoadingState label="Running report…" />
            ) : report.isError ? (
              <ErrorState error={report.error} onRetry={() => report.refetch()} />
            ) : (
              <>
                <div className="section-heading">
                  <div><p className="eyebrow">{report.data.report_id}</p><h2>{report.data.title}</h2></div>
                  <span className="result-count">{report.data.row_count} rows</span>
                </div>
                <p className="field-hint">Source query: {report.data.sql_file}</p>
                {report.data.rows?.length ? (
                  <DataTable
                    caption={`${report.data.report_id}: ${report.data.title}`}
                    rows={report.data.rows}
                    columns={columns}
                  />
                ) : (
                  <EmptyState title="No report rows" detail="The report ran successfully and returned no data for the current database." />
                )}
              </>
            )}
          </section>
        </section>
      )}
    </>
  );
}
