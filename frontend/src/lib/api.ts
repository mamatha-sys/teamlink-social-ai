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
  const fallback =
    response.status >= 500 ? "unavailable" : response.status === 422 ? "invalid_form" : "unknown";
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
  integrations: Integration[];
};

export type Integration = { key: string; adapter: string; is_mock: boolean };

export type BrandKit = {
  name: string;
  industry: string;
  city: string;
  languages: string[];
  is_sensitive: boolean;
  description: string;
  audience: string;
  tone: string;
  call_to_action: string;
  website: string;
  phone: string;
  colours: string[];
  do: string[];
  dont: string[];
  banned_phrases: string[];
};
export type BrandSummary = { id: string; name: string; industry: string | null; city: string | null };
export type Brand = { id: string; version: number; kit: BrandKit };

export type CampaignSummary = {
  id: string;
  name: string;
  brand: string;
  status: string;
  error_code: string | null;
  start_date: string;
  end_date: string;
};

export type Idea = {
  id: string;
  topic: string;
  angle: string;
  pillar: string;
  format: string;
  language: string;
  skipped: boolean;
  planned_date: string;
  post_time: string;
  platforms: string[];
};

export type Plan = {
  version: number;
  is_mock: boolean;
  decision: string;
  strategy: {
    summary: string;
    persona: string;
    pillars: { name: string; purpose: string }[];
    key_messages: string[];
  };
  ideas: Idea[];
  estimate_inr: number;
};

export type Campaign = CampaignSummary & {
  brief: {
    text: string;
    offer?: string;
    audience?: string;
    location?: string;
    sensitive_topics?: string[];
    missing?: string[];
  };
  objective: string;
  languages: string[];
  platforms: string[];
  posts_per_week: number;
  post_time: string;
  risk_tier: string;
  spending: {
    campaign_inr: number;
    campaign_cap_inr: number;
    month_inr: number;
    month_cap_inr: number;
  };
  runs: {
    agent: string;
    name: string;
    step: string;
    status: string;
    is_mock: boolean;
    cost_inr: number;
  }[];
  plan: Plan | null;
};

export type Estimate = { posts: number; max_posts: number; low_inr: number; high_inr: number };
