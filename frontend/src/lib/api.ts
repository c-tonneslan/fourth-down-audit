// In production (Vercel multi-service deploy), the FastAPI service is mounted at
// `/_/backend`. Locally, fall back to the uvicorn dev port. Override either via
// `NEXT_PUBLIC_API_BASE`.
const DEFAULT_BASE =
  process.env.NODE_ENV === "production" ? "/_/backend" : "http://127.0.0.1:8001";
export const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? DEFAULT_BASE;

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    signal,
    next: { revalidate: 60 },
  });
  if (!res.ok) {
    throw new Error(`API ${path} -> ${res.status}`);
  }
  return res.json();
}
