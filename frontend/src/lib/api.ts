/**
 * Resolve the API base URL.
 *
 * Server-side fetch (Next.js server components) needs an absolute URL — Node's
 * undici parser rejects bare paths. Client-side fetch is fine with a relative
 * `/_/backend` path because the browser resolves it against the page origin.
 *
 * Precedence:
 *   1. `NEXT_PUBLIC_API_BASE` (explicit override, e.g. point at a Render URL)
 *   2. Client-side: relative `/_/backend` in production, dev port locally
 *   3. Server-side on Vercel: `https://${VERCEL_URL}/_/backend`
 *   4. Server-side locally: dev port
 */
export function getApiBase(): string {
  const override = process.env.NEXT_PUBLIC_API_BASE;
  if (override) return override;

  const isProd = process.env.NODE_ENV === "production";
  const onClient = typeof window !== "undefined";

  if (onClient) {
    return isProd ? "/_/backend" : "http://127.0.0.1:8001";
  }

  // Server-side path. Prefer the production alias over the deployment-specific
  // VERCEL_URL because the latter is gated by Vercel Deployment Protection on
  // Hobby plans and returns 401 to unauthenticated server-side fetches.
  const host =
    process.env.VERCEL_PROJECT_PRODUCTION_URL ?? process.env.VERCEL_URL;
  if (host) return `https://${host}/_/backend`;
  return isProd ? "/_/backend" : "http://127.0.0.1:8001";
}

export const API_BASE = getApiBase();

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  const res = await fetch(`${getApiBase()}${path}`, {
    signal,
    next: { revalidate: 60 },
  });
  if (!res.ok) {
    throw new Error(`API ${path} -> ${res.status}`);
  }
  return res.json();
}
