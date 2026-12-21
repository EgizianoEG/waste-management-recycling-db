import { AlertCircle, RefreshCw } from 'lucide-react';

export function LoadingState({ label = 'Loading…' }) {
  return <p className="state-message" role="status">{label}</p>;
}

export function ErrorState({ error, onRetry }) {
  return (
    <section className="state-panel error-panel" role="alert">
      <AlertCircle aria-hidden="true" />
      <div>
        <h2>We couldn’t load this information</h2>
        <p>{error?.message || 'Please try again.'}</p>
        {onRetry && (
          <button className="button button-secondary" type="button" onClick={onRetry}>
            <RefreshCw size={16} aria-hidden="true" />
            Retry
          </button>
        )}
      </div>
    </section>
  );
}

export function EmptyState({ title = 'Nothing to show yet', detail = 'There are no records to display.' }) {
  return (
    <section className="state-panel">
      <h2>{title}</h2>
      <p>{detail}</p>
    </section>
  );
}
