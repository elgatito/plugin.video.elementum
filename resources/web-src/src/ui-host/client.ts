// This tab's side of Elementum's UI host: its id is sent with every request, so the dialogs of its own actions
// come back to it, not to Kodi.
export const uiClientHeader = 'X-Elementum-UI-Client';
export const clientId = `web-${Math.random().toString(36).slice(2, 14)}`;

const plainFetch = window.fetch.bind(window);

export const sendClientId = (): void => {
  window.fetch = (input: RequestInfo | URL, init?: RequestInit) => {
    const headers = new Headers(init?.headers);
    headers.set(uiClientHeader, clientId);
    return plainFetch(input, { ...init, headers });
  };
};

export interface UIProgress {
  id: string;
  percent: number;
  heading: string;
  line: string;
  done: boolean;
}

export interface UIEvent {
  id: string;
  seq: number;
  kind: 'notify' | 'confirm' | 'select' | 'input' | 'text' | 'progress' | 'cancelled';
  title: string;
  message: string;
  options?: string[];
  preselect?: number[];
  multi?: boolean;
  default?: unknown;
  hidden?: boolean;
  timeout_s?: number;
  progress?: UIProgress;
}

export interface UIBatch {
  seq: number;
  epoch: string;
  events: UIEvent[];
}

export interface UIAnswer {
  yes?: boolean;
  selected?: number[];
  text?: string;
  cancel?: boolean;
}

// Empty when accepted or no longer open, else why the answer was refused
export async function sendAnswer(id: string, answer: UIAnswer): Promise<string> {
  const response = await fetch(`/webui/requests/${id}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ client_id: clientId, ...answer }),
  });
  if (response.status !== 400) return '';
  const body = (await response.json().catch(() => ({}))) as { error?: { message?: string } };
  return body.error?.message ?? response.statusText;
}
