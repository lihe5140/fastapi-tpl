// A failed page read can use a full-page result. Form submissions keep their
// local error feedback so the user can correct the input or retry.
export function getPageErrorStatus(error: unknown): '403' | '500' | undefined {
  const status = (error as { response?: { status?: number } } | null)?.response
    ?.status;
  if (status === 403) return '403';
  if (status !== undefined && status >= 500 && status < 600) return '500';
  return undefined;
}
