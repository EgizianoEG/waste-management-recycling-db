import { Component } from 'react';
import { AlertCircle, RefreshCw } from 'lucide-react';

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  render() {
    if (this.state.error) {
      return (
        <main className="standalone-page">
          <section className="panel state-panel error-panel" role="alert">
            <AlertCircle aria-hidden="true" />
            <div>
              <h1>Something went wrong</h1>
              <p>{this.state.error.message || 'An unexpected rendering error occurred.'}</p>
              <button
                className="button button-secondary"
                type="button"
                onClick={() => {
                  this.setState({ error: null });
                  window.location.reload();
                }}
              >
                <RefreshCw size={16} aria-hidden="true" />
                Reload page
              </button>
            </div>
          </section>
        </main>
      );
    }
    return this.props.children;
  }
}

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
