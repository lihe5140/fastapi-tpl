import { getIntl } from '@umijs/max';
import { Button, Card, Result } from 'antd';
import React from 'react';
import ExceptionResult from '../ExceptionResult';

function isChunkLoadError(error: Error): boolean {
  return (
    error.name === 'ChunkLoadError' ||
    /(?:loading|failed to load) (?:css )?chunk/i.test(error.message) ||
    /Failed to fetch dynamically imported module/i.test(error.message)
  );
}

function renderErrorFallback(
  error: Error,
  isOnline: boolean,
  onRetry: () => void,
  onReload: () => void,
) {
  if (!isChunkLoadError(error)) {
    return <ExceptionResult status="500" onRetry={onReload} />;
  }

  const intl = getIntl();
  const isOffline = !isOnline;

  return (
    <Card variant="borderless" style={{ margin: 24 }}>
      <Result
        status="error"
        title={intl.formatMessage({
          id: 'app.error.chunk.title',
          defaultMessage: 'Failed to load page',
        })}
        subTitle={intl.formatMessage({
          id: isOffline
            ? 'app.error.chunk.description.offline'
            : 'app.error.chunk.description.online',
          defaultMessage: isOffline
            ? 'Your network connection has been lost. Please check your connection and reload.'
            : 'Page resources failed to load. Please reload and try again.',
        })}
        extra={[
          <Button type="primary" key="retry" onClick={onRetry}>
            {intl.formatMessage({
              id: 'app.error.retry',
              defaultMessage: 'Retry',
            })}
          </Button>,
          <Button key="reload" onClick={onReload}>
            {intl.formatMessage({
              id: 'app.error.reload',
              defaultMessage: 'Reload Page',
            })}
          </Button>,
          <Button href="/" key="home">
            {intl.formatMessage({
              id: 'app.error.home',
              defaultMessage: 'Back Home',
            })}
          </Button>,
        ]}
      />
    </Card>
  );
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
  isOnline: boolean;
  retryCount: number;
}

export default class ErrorBoundary extends React.Component<
  { children: React.ReactNode },
  ErrorBoundaryState
> {
  state: ErrorBoundaryState = {
    hasError: false,
    error: null,
    isOnline: typeof navigator !== 'undefined' ? navigator.onLine : true,
    retryCount: 0,
  };

  static getDerivedStateFromError(error: Error): Partial<ErrorBoundaryState> {
    return { hasError: true, error };
  }

  componentDidMount() {
    window.addEventListener('online', this.handleOnline);
    window.addEventListener('offline', this.handleOffline);
  }

  componentWillUnmount() {
    window.removeEventListener('online', this.handleOnline);
    window.removeEventListener('offline', this.handleOffline);
  }

  handleOnline = () => {
    this.setState({ isOnline: true });
    if (
      this.state.hasError &&
      this.state.error &&
      isChunkLoadError(this.state.error)
    ) {
      window.location.reload();
    }
  };

  handleOffline = () => {
    this.setState({ isOnline: false });
  };

  componentDidCatch(error: Error, info: React.ErrorInfo) {
    console.error('[ErrorBoundary]', error, info.componentStack);
  }

  handleRetry = () => {
    // Incrementing retryCount changes the key on the children fragment,
    // forcing React to unmount and remount all lazy components.
    // This causes React.lazy to re-execute import() for the failed chunk.
    this.setState((prev) => ({
      hasError: false,
      error: null,
      retryCount: prev.retryCount + 1,
    }));
  };

  handleReload = () => {
    window.location.reload();
  };

  render() {
    if (!this.state.hasError || !this.state.error) {
      return (
        <React.Fragment key={this.state.retryCount}>
          {this.props.children}
        </React.Fragment>
      );
    }
    return renderErrorFallback(
      this.state.error,
      this.state.isOnline,
      this.handleRetry,
      this.handleReload,
    );
  }
}
