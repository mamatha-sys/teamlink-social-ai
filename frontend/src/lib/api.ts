export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
  ) {
    super(code);
  }
}

function csrfToken(): string {
  return document.cookie.match(/(?:^|; )tl_csrf=([^;]*)/)?.[1] ?? "";
}

async function send(method: string, path: string, body?: unknown): Promise<Response> {
  const headers: Record<string, string> = {};
  if (method !== "GET") headers["X-CSRF-Token"] = csrfToken();
  if (body !== undefined) headers["Content-Type"] = "application/json";
  try {
    return await fetch(`/api/v1${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
    });
  } catch {
    throw new ApiError(0, "unavailable");
  }
}

let refreshing: Promise<boolean> | null = null;

/** Gets a new access cookie. Calls made at the same time share one refresh. */
function refreshSession(): Promise<boolean> {
  refreshing ??= send("POST", "/auth/refresh")
    // 409: another tab has just refreshed, so its new cookies are already in place.
    .then((r) => r.ok || r.status === 409)
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

export async function api<T = void>(method: string, path: string, body?: unknown): Promise<T> {
  let response = await send(method, path, body);
  if (response.status === 401 && path !== "/auth/login" && (await refreshSession())) {
    response = await send(method, path, body);
  }
  if (response.ok) {
    return (response.status === 204 ? undefined : await response.json()) as T;
  }
  const detail: unknown = await response
    .json()
    .then((data: { detail?: unknown }) => data.detail)
    .catch(() => undefined);
  const fallback = response.status >= 500 ? "unavailable" : "unknown";
  throw new ApiError(response.status, typeof detail === "string" ? detail : fallback);
}

export type Me = {
  email: string;
  full_name: string;
  organization: string;
  role: string;
  permissions: string[];
};

export type SystemStatus = {
  environment: string;
  checks: Record<string, boolean>;
  integrations: { key: string; adapter: string; is_mock: boolean }[];
};
