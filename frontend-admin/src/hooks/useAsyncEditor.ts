import { useState } from 'react';
import { backendError } from '@/services/backend';

type Session<T> = {
  editor: T;
  load?: () => Promise<T>;
  error?: string;
};

// 同一记录可能被关闭后重新打开，只有当前抽屉的请求可以更新表单。
export function useAsyncEditor<T>() {
  const [session, setSession] = useState<Session<T>>();
  const open = (editor: T, load?: () => Promise<T>) => {
    const pending = { editor, load };
    setSession(pending);
    if (!load) return;
    load().then(
      (data) =>
        setSession((current) =>
          current === pending ? { editor: data } : current,
        ),
      (error) =>
        setSession((current) =>
          current === pending
            ? { ...pending, error: backendError(error) }
            : current,
        ),
    );
  };
  return {
    editor: session?.editor,
    open,
    drawerProps: {
      open: !!session,
      onClose: () => setSession(undefined),
      loading: !!session?.load && !session.error,
      error: session?.error,
      onRetry: () => session && open(session.editor, session.load),
    },
  };
}
