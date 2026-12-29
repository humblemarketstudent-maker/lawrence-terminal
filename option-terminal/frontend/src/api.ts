import type { Board, IbkrConfig, IbkrStatus, Panel, UnderlyingView } from "./types.ts";

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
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
  panel: (symbol: string, expiry?: string) => {
    const query = expiry ? `?expiry=${encodeURIComponent(expiry)}` : "";
    return getJSON<Panel>(`/api/panel/${encodeURIComponent(symbol)}${query}`);
  },
  underlying: (symbol: string) => getJSON<UnderlyingView>(`/api/underlying/${encodeURIComponent(symbol)}`),
  resolve: (q: string) => getJSON<{ id: string }>(`/api/resolve?q=${encodeURIComponent(q)}`),
  ibkrConfig: () => getJSON<IbkrConfig>("/api/ibkr/config"),
  saveIbkrConfig: (body: { transport: string; host: string; port: number; clientId: number }) =>
    sendJSON<{ config: IbkrConfig; status: IbkrStatus }>("/api/ibkr/config", body),
};
