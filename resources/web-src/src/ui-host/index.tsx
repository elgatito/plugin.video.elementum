import React, { useEffect, useState } from 'react';
import { Button, Message, Progress } from 'semantic-ui-react';
import { language } from '../i18n';
import { clientId, sendAnswer, UIAnswer, UIBatch, UIEvent, UIProgress } from './client';
import UiDialog from './dialog';

interface Toast {
  key: number;
  title: string;
  message: string;
}

const toastFor = 8000;
const retryAfter = 10000;
let lastToast = 0;

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

// Elementum's dialogs, progress and notifications for this tab: the ones of its own actions, and the others when
// no Kodi is connected. The daemon holds each request until there is an event.
const UiHost = (): JSX.Element => {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const [dialogs, setDialogs] = useState<UIEvent[]>([]);
  const [progress, setProgress] = useState<(UIProgress & { title: string })[]>([]);
  const [error, setError] = useState('');

  const dismiss = (key: number) => setToasts((list) => list.filter((n) => n.key !== key));
  const close = (id: string) => {
    setDialogs((list) => list.filter((d) => d.id !== id));
    setProgress((list) => list.filter((p) => p.id !== id));
  };

  useEffect(() => {
    const abort = new AbortController();
    const handle = (ev: UIEvent) => {
      if (ev.kind === 'notify') {
        const key = ++lastToast;
        setToasts((list) => [...list, { key, title: ev.title, message: ev.message }]);
        setTimeout(() => dismiss(key), toastFor);
      } else if (ev.kind === 'progress' && ev.progress) {
        const p = { ...ev.progress, title: ev.title };
        setProgress((list) => (p.done ? list.filter((x) => x.id !== p.id) : [...list.filter((x) => x.id !== p.id), p]));
      } else if (ev.kind === 'cancelled') {
        close(ev.id);
      } else if (ev.kind !== 'progress') {
        setDialogs((list) => (list.some((d) => d.id === ev.id) ? list : [...list, ev]));
      }
    };
    const poll = async () => {
      let since: number | undefined;
      let epoch = '';
      while (!abort.signal.aborted) {
        try {
          const query = new URLSearchParams({ client_id: clientId, lang: language, wait: '25' });
          if (since !== undefined) query.set('since', String(since));
          if (epoch) query.set('epoch', epoch);
          const response = await fetch(`/webui/events?${query.toString()}`, { signal: abort.signal });
          if (!response.ok) throw new Error(response.statusText);
          const newEpoch = response.headers.get('X-UI-Epoch') ?? '';
          if (epoch && newEpoch !== epoch) {
            // Elementum restarted, nothing that was open exists anymore
            setDialogs([]);
            setProgress([]);
          }
          epoch = newEpoch;
          if (response.status === 204) continue;
          const batch = (await response.json()) as UIBatch;
          since = batch.seq;
          batch.events.forEach(handle);
        } catch {
          // Daemon restarts, or is older than /webui/events
          if (!abort.signal.aborted) await sleep(retryAfter);
        }
      }
    };
    void poll();
    return () => abort.abort();
  }, []);

  const answer = async (ev: UIEvent, a: UIAnswer) => {
    const refused = await sendAnswer(ev.id, a);
    setError(refused);
    if (!refused) close(ev.id);
  };

  return (
    <>
      <div className="ui-host">
        {progress.map((p) => (
          <Message key={p.id} className="ui-host-progress">
            <Button
              basic
              compact
              size="mini"
              icon="close"
              floated="right"
              onClick={() => {
                close(p.id);
                void sendAnswer(p.id, { cancel: true });
              }}
            />
            <Message.Header>{p.heading || p.title}</Message.Header>
            <p>{p.line}</p>
            <Progress percent={p.percent} size="tiny" indicating />
          </Message>
        ))}
        {toasts.map((n) => (
          <Message key={n.key} info header={n.title} content={n.message} onDismiss={() => dismiss(n.key)} />
        ))}
      </div>
      {dialogs.length > 0 && <UiDialog key={dialogs[0].id} ev={dialogs[0]} error={error} onAnswer={(a) => void answer(dialogs[0], a)} />}
    </>
  );
};

export default UiHost;
