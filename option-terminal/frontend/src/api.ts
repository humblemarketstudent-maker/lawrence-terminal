import type { Board, IbkrConfig, IbkrStatus, PanelResponse, UnderlyingView } from "./types.ts";

async function getJSON<T>(path: string, timeoutMs = 55000): Promise<T> {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(path, { signal: controller.signal });
    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || `Request failed: ${response.status}`);
    }
    return (await response.json()) as T;
  } finally {
    window.clearTimeout(timer);
  }
}

async function sendJSON<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export const api = {
  board: () => getJSON<Board>("/api/board"),
  ibkrStatus: () => getJSON<IbkrStatus>("/api/ibkr/status", 15000),
  panel: (symbol: string, expiry?: string) => {
    const query = expiry ? `?expiry=${encodeURIComponent(expiry)}` : "";
    return getJSON<PanelResponse>(`/api/panel/${encodeURIComponent(symbol)}${query}`, 90000);
  },
  panelEvents: async (symbol: string, expiry: string | undefined, onEvent: (panel: PanelResponse) => void) => {
    const query = expiry ? `?expiry=${encodeURIComponent(expiry)}` : "";
    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), 90000);
    try {
      const response = await fetch(`/api/panel/${encodeURIComponent(symbol)}/events${query}`, { signal: controller.signal });
      if (!response.ok || !response.body) {
        const detail = await response.text();
        throw new Error(detail || `Request failed: ${response.status}`);
      }
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let pending = "";
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        pending += decoder.decode(value, { stream: true });
        const lines = pending.split("\n");
        pending = lines.pop() ?? "";
        for (const line of lines) {
          if (line.trim()) onEvent(JSON.parse(line) as PanelResponse);
        }
      }
      if (pending.trim()) onEvent(JSON.parse(pending) as PanelResponse);
    } finally {
      window.clearTimeout(timer);
    }
  },
  underlying: (symbol: string) => getJSON<UnderlyingView>(`/api/underlying/${encodeURIComponent(symbol)}`),
  resolve: (q: string) => getJSON<{ id: string }>(`/api/resolve?q=${encodeURIComponent(q)}`),
  ibkrConfig: () => getJSON<IbkrConfig>("/api/ibkr/config"),
  saveIbkrConfig: (body: { transport: string; host: string; port: number; clientId: number }) =>
    sendJSON<{ config: IbkrConfig; status: IbkrStatus }>("/api/ibkr/config", body),
};
