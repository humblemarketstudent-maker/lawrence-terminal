import type { Book, Desk } from "./types.ts";

async function getJSON<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }
  return (await response.json()) as T;
}

export const api = {
  book: () => getJSON<Book>("/api/book"),
  desk: (symbol: string, expiry?: string) => {
    const query = expiry ? `?expiry=${encodeURIComponent(expiry)}` : "";
    return getJSON<Desk>(`/api/desk/${encodeURIComponent(symbol)}${query}`);
  },
  resolve: (q: string) => getJSON<{ id: string }>(`/api/resolve?q=${encodeURIComponent(q)}`),
};
