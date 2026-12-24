import React, { useEffect, useState } from 'react';
import { Message } from 'semantic-ui-react';
import { language } from '../i18n';

interface INotice {
  title: string;
  message: string;
}

interface IShownNotice extends INotice {
  key: number;
}

// One id per page, the daemon keeps toasts for it between polls
const clientId = `web-${Math.random().toString(36).slice(2, 12)}`;
const showFor = 8000;
const retryAfter = 10000;

let lastKey = 0;

// Elementum's toasts: daemon holds each request until there is one, so the next request is sent at once
const Notices = (): JSX.Element => {
  const [notices, setNotices] = useState<IShownNotice[]>([]);
  const dismiss = (key: number) => setNotices((list) => list.filter((n) => n.key !== key));

  useEffect(() => {
    const abort = new AbortController();
    const poll = async () => {
      while (!abort.signal.aborted) {
        try {
          const response = await fetch(`/notices?client_id=${clientId}&lang=${language}`, { signal: abort.signal });
          if (!response.ok) throw new Error(response.statusText);
          for (const notice of (await response.json()) as INotice[]) {
            const key = ++lastKey;
            setNotices((list) => [...list, { ...notice, key }]);
            setTimeout(() => dismiss(key), showFor);
          }
        } catch {
          // Daemon restarts, or is older than /notices
          if (!abort.signal.aborted) await new Promise((resolve) => setTimeout(resolve, retryAfter));
        }
      }
    };
    void poll();
    return () => abort.abort();
  }, []);

  return (
    <div className="notices">
      {notices.map((n) => (
        <Message key={n.key} info header={n.title} content={n.message} onDismiss={() => dismiss(n.key)} />
      ))}
    </div>
  );
};

export default Notices;
