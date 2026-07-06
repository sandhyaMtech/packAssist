/**
 * Thin fetch wrapper around the PackAssist FastAPI backend.
 *
 * All endpoints are relative by default so the Vite dev proxy (or same-origin
 * production hosting) forwards them to the backend. Set `VITE_API_BASE_URL` to
 * target an absolute backend origin. This is the ONLY place that knows the base
 * URL and error-body shape, so services above it stay transport-agnostic.
 */
import type { ErrorResponse } from "@/types";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

/** Error thrown for non-2xx responses, carrying the backend's structured body. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  constructor(status: number, code: string, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export function apiUrl(path: string): string {
  return `${BASE_URL}${path}`;
}

async function toApiError(response: Response): Promise<ApiError> {
  let code = `HTTP_${response.status}`;
  let detail = response.statusText || "Request failed";
  try {
    const body = (await response.json()) as Partial<ErrorResponse>;
    if (body?.detail) detail = body.detail;
    if (body?.error) code = body.error;
  } catch {
    /* non-JSON body — keep defaults */
  }
  return new ApiError(response.status, code, detail);
}

/** GET a JSON resource. `expectedStatuses` allows non-200 codes (e.g. 503). */
export async function getJson<T>(
  path: string,
  { signal, allowStatuses = [] }: { signal?: AbortSignal; allowStatuses?: number[] } = {},
): Promise<T> {
  const response = await fetch(apiUrl(path), {
    method: "GET",
    headers: { Accept: "application/json" },
    signal,
  });
  if (!response.ok && !allowStatuses.includes(response.status)) {
    throw await toApiError(response);
  }
  return (await response.json()) as T;
}

/** POST a JSON body and parse a JSON response. */
export async function postJson<T>(
  path: string,
  body: unknown,
  { signal }: { signal?: AbortSignal } = {},
): Promise<T> {
  const response = await fetch(apiUrl(path), {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!response.ok) throw await toApiError(response);
  return (await response.json()) as T;
}
