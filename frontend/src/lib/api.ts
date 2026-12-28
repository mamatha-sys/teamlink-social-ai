export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    /** What is wrong with an edited post, one sentence each. */
    readonly problems: string[] = [],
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
  const file = body instanceof Blob;
  if (body !== undefined && !file) headers["Content-Type"] = "application/json";
  try {
    return await fetch(`/api/v1${path}`, {
      method,
      headers,
      body: body === undefined || file ? body : JSON.stringify(body),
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
  if (typeof detail === "object" && detail && "problems" in detail) {
    throw new ApiError(response.status, "content_rules", detail.problems as string[]);
  }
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

export type Connection = {
  service: string;
  source: "app" | "env" | "off";
  fields: { name: string; secret: boolean; filled: boolean; shown: string }[];
};

export type Connections = {
  can_edit: boolean;
  redirect_google: string;
  redirect_meta: string;
  services: Connection[];
};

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
  voice: string;
  colours: string[];
  do: string[];
  dont: string[];
  banned_phrases: string[];
};
export type BrandSummary = {
  id: string;
  name: string;
  industry: string | null;
  city: string | null;
  logo_id: string | null;
  colours: string[];
};
export type Brand = { id: string; version: number; kit: BrandKit; logo_id: string | null };

export type CampaignSummary = {
  id: string;
  name: string;
  brand: string;
  status: string;
  error_code: string | null;
  start_date: string;
  end_date: string;
};

export type CampaignRow = CampaignSummary & { posts: number; waiting: number; published: number };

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

export type PostSummary = {
  id: string;
  campaign_id: string;
  campaign: string;
  brand: string;
  title: string;
  format: string;
  language: string;
  status: string;
  error_code: string | null;
  risk_tier: string;
  planned_date: string;
  post_time: string;
  platforms: string[];
  score: number | null;
  open_flags: number;
  /** What the person is asked to approve now. */
  waiting_for: "words" | "post" | null;
  thumb_id: string | null;
  goes_out_at: string | null;
};

export type Scene = { seconds: number; voiceover: string; on_screen_text: string; visual: string };
export type Slide = { heading: string; text: string; visual: string };
export type PlatformText = {
  platform: string;
  title: string;
  caption: string;
  hashtags: string[];
  tags: string[];
};
export type PostContent = { scenes: Scene[]; slides: Slide[]; posts: PlatformText[] };
export type Flag = {
  id: string;
  kind: string;
  quote: string;
  reason: string;
  confirmed_by: string | null;
};

export type Post = PostSummary & {
  angle: string;
  /** Names exactly what is on the screen. The server refuses decisions about anything else. */
  seen: string;
  is_mock: boolean;
  content:
    | (PostContent & { claims: { quote: string; kind: string; source_quote: string }[] })
    | null;
  platform_posts: {
    platform: string;
    title: string | null;
    text: string;
    tags: string[];
    ai_generated: boolean;
    account: string | null;
    first_post_done: boolean;
  }[];
  media: { id: string; kind: string; is_mock: boolean; cover_id: string | null }[];
  media_report: {
    is_mock: boolean;
    checks: { name: string; value: string | number | null; ok: boolean }[];
  } | null;
  credits: { site: string; author: string; page: string }[];
  report: {
    score: number;
    pass_score: number;
    passed: boolean;
    is_mock: boolean;
    scores: Record<string, number>;
    problems: { where: string; what: string; fix: string }[];
  } | null;
  flags: Flag[];
  versions: {
    version: number;
    author: string;
    is_mock: boolean;
    created_at: string;
    score: number | null;
  }[];
  decisions: { decision: string; by: string; at: string; comments: string | null }[];
  cost_inr: number;
  needs_second_person: boolean;
};

export type Account = {
  id: string;
  brand_id: string;
  brand: string;
  platform: string;
  name: string;
  handle: string | null;
  status: string;
  is_mock: boolean;
  paused: boolean;
  first_post_done: boolean;
  connected_at: string;
  connected_by: string | null;
};

export type Job = {
  id: string;
  post_id: string;
  title: string;
  platform: string;
  account: string;
  is_mock: boolean;
  status: string;
  scheduled_at: string;
  published_at: string | null;
  url: string | null;
  error_code: string | null;
  error: string | null;
  manual_step: string | null;
};

export type Controls = {
  paused: boolean;
  paused_by: string | null;
  paused_at: string | null;
  stopped_for_everyone: boolean;
};

export type Costs = {
  month_inr: number;
  reserved_inr: number;
  monthly_cap_inr: number;
  campaign_cap_inr: number;
  warning: boolean;
  by_category: { key: string; inr: number }[];
  by_provider: { key: string; inr: number }[];
  campaigns: {
    id: string;
    name: string;
    month_inr: number;
    total_inr: number;
    cap_inr: number;
    posts: number;
  }[];
  months: { month: string; inr: number }[];
};

export type PostResult = {
  post_id: string;
  title: string;
  format: string;
  language: string;
  platform: string;
  campaign: string;
  published_at: string;
  url: string | null;
  is_mock: boolean;
  measured_at: string | null;
  views: number | null;
  reach: number | null;
  likes: number | null;
  comments: number | null;
  shares: number | null;
  saves: number | null;
  avg_view_duration_seconds: number | null;
  engagement_rate: number | null;
  interactions_per_view: number | null;
};

export type Results = {
  days: number;
  has_mock: boolean;
  platforms: {
    platform: string;
    posts: number;
    views: number | null;
    interactions: number | null;
    interactions_per_view: number | null;
  }[];
  posts: PostResult[];
};

export type Attention = { kind: string; count: number; detail: string | null };
