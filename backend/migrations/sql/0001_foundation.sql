-- Foundation schema: Sections 14 and 15 of docs/product-plan.md, limited to the MVP.
-- Additions and omissions compared with the plan are listed in docs/DECISIONS.md.
-- Needs PostgreSQL 18 (uuidv7 is built in).

-- pgvector is for comparing topics in a later phase. No table uses it yet, and there is no
-- ready-made build of it for PostgreSQL 18 on Windows, so its absence is not an error.
DO $$ BEGIN
  IF EXISTS (SELECT 1 FROM pg_available_extensions WHERE name = 'vector') THEN
    CREATE EXTENSION IF NOT EXISTS vector;
  END IF;
END $$;

CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  NEW.updated_at := now();
  RETURN NEW;
END $$;

CREATE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;

-- The tenant of the current transaction. NULL (matching no row) when it is not set.
CREATE FUNCTION current_org_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT nullif(current_setting('app.current_org_id', true), '')::uuid
$$;

CREATE FUNCTION current_user_id() RETURNS uuid LANGUAGE sql STABLE AS $$
  SELECT nullif(current_setting('app.current_user_id', true), '')::uuid
$$;

-- ---------------------------------------------------------------- identity

CREATE TABLE organizations (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  name text NOT NULL,
  slug text NOT NULL,
  plan text NOT NULL DEFAULT 'internal' CHECK (plan IN ('trial','starter','pro','agency','internal')),
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','suspended','closed')),
  default_timezone text NOT NULL DEFAULT 'Asia/Kolkata',
  settings jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);
CREATE UNIQUE INDEX organizations_slug_uq ON organizations (slug) WHERE deleted_at IS NULL;

CREATE TABLE users (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  email text NOT NULL,
  full_name text NOT NULL,
  password_hash text,  -- product login only (argon2id), never a social media password
  auth_provider text NOT NULL DEFAULT 'password' CHECK (auth_provider IN ('password','google','microsoft')),
  locale text NOT NULL DEFAULT 'te-IN',
  last_login_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz
);
CREATE UNIQUE INDEX users_email_uq ON users (lower(email)) WHERE deleted_at IS NULL;

CREATE TABLE roles (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = system role
  key text NOT NULL,
  name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (org_id, key)
);

CREATE TABLE permissions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  key text NOT NULL UNIQUE,
  description text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE role_permissions (
  role_id uuid NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_id uuid NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
  PRIMARY KEY (role_id, permission_id)
);

CREATE TABLE memberships (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  role_id uuid NOT NULL REFERENCES roles(id),
  status text NOT NULL DEFAULT 'invited' CHECK (status IN ('invited','active','disabled')),
  invited_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, user_id)
);
CREATE INDEX memberships_user_idx ON memberships (user_id);

-- Login sessions. Read before the tenant is known, so this table has no tenant policy.
-- Only a hash of the refresh token is stored.
CREATE TABLE user_sessions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  family_id uuid NOT NULL,
  user_id uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  token_hash bytea NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  rotated_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX user_sessions_family_idx ON user_sessions (family_id);
CREATE INDEX user_sessions_user_idx ON user_sessions (user_id);

-- ---------------------------------------------------------------- brands and accounts

CREATE TABLE brands (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  name text NOT NULL,
  industry text,
  primary_language text NOT NULL DEFAULT 'te',
  languages text[] NOT NULL DEFAULT '{te,en}',
  city text,
  is_sensitive_category boolean NOT NULL DEFAULT false,  -- health, finance, legal, politics
  approval_mode text NOT NULL DEFAULT 'manual' CHECK (approval_mode IN ('manual','auto_low_risk')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  CHECK (NOT (is_sensitive_category AND approval_mode = 'auto_low_risk'))
);
CREATE UNIQUE INDEX brands_org_name_uq ON brands (org_id, lower(name)) WHERE deleted_at IS NULL;

CREATE TABLE brand_guidelines (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  brand_id uuid NOT NULL,
  version int NOT NULL CHECK (version > 0),
  is_current boolean NOT NULL DEFAULT false,
  tone text NOT NULL DEFAULT '',
  guidelines jsonb NOT NULL DEFAULT '{}',
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  UNIQUE (brand_id, version),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX brand_guidelines_current_uq ON brand_guidelines (brand_id) WHERE is_current;

CREATE TABLE social_accounts (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  brand_id uuid NOT NULL,
  platform text NOT NULL CHECK (platform IN
    ('youtube','instagram','facebook','linkedin','x','pinterest','threads','google_business')),
  platform_account_id text NOT NULL,
  display_name text NOT NULL,
  handle text,
  status text NOT NULL DEFAULT 'connected' CHECK (status IN ('connected','needs_reauth','revoked','disabled')),
  first_publish_approved_at timestamptz,  -- NULL = first publish still needs manual approval
  platform_meta jsonb NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id)
);
CREATE UNIQUE INDEX social_accounts_platform_uq
  ON social_accounts (platform, platform_account_id) WHERE deleted_at IS NULL;
CREATE INDEX social_accounts_brand_idx ON social_accounts (org_id, brand_id);

CREATE TABLE oauth_connections (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  social_account_id uuid NOT NULL,
  provider text NOT NULL CHECK (provider IN ('google','meta','linkedin','x','pinterest')),
  access_token_ciphertext bytea NOT NULL,
  refresh_token_ciphertext bytea,
  wrapped_dek bytea NOT NULL,
  kms_key_id text NOT NULL,
  scopes text[] NOT NULL,
  access_expires_at timestamptz,
  refresh_expires_at timestamptz,
  status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','expired','revoked')),
  last_refreshed_at timestamptz,
  connected_by uuid REFERENCES users(id),
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, social_account_id) REFERENCES social_accounts (org_id, id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX oauth_connections_active_uq ON oauth_connections (social_account_id) WHERE status = 'active';
CREATE INDEX oauth_connections_expiry_idx ON oauth_connections (access_expires_at) WHERE status = 'active';

-- ---------------------------------------------------------------- catalogs and workflow runs

CREATE TABLE api_providers (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  key text NOT NULL UNIQUE,
  category text NOT NULL CHECK (category IN ('llm','tts','stt','image','video','avatar','social','search')),
  adapter_class text NOT NULL,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ai_agents (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  code text NOT NULL UNIQUE CHECK (code ~ '^A[0-9]{2}$'),
  name text NOT NULL,
  description text,
  is_active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE workflows (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = system template
  key text NOT NULL,
  version int NOT NULL DEFAULT 1 CHECK (version > 0),
  name text NOT NULL,
  status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','published','archived')),
  temporal_workflow_type text NOT NULL,
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (org_id, key, version)
);

CREATE TABLE workflow_executions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  workflow_id uuid NOT NULL REFERENCES workflows(id),
  brand_id uuid,
  temporal_workflow_id text NOT NULL UNIQUE,
  temporal_run_id text,
  status text NOT NULL DEFAULT 'queued' CHECK (status IN
    ('queued','running','waiting_approval','succeeded','failed','cancelled','timed_out')),
  input jsonb NOT NULL DEFAULT '{}',
  budget_usd numeric(12,4),
  cost_usd numeric(12,4) NOT NULL DEFAULT 0,
  error_message text,
  started_by uuid REFERENCES users(id),
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id)
);
CREATE INDEX workflow_executions_org_status_idx ON workflow_executions (org_id, status, created_at DESC);

CREATE TABLE agent_executions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  agent_id uuid NOT NULL REFERENCES ai_agents(id),
  workflow_execution_id uuid,
  node_key text,
  attempt int NOT NULL DEFAULT 1 CHECK (attempt > 0),
  status text NOT NULL DEFAULT 'running' CHECK (status IN ('running','succeeded','failed','cancelled','skipped')),
  api_provider_id uuid REFERENCES api_providers(id),
  model text,
  input_tokens bigint NOT NULL DEFAULT 0,
  output_tokens bigint NOT NULL DEFAULT 0,
  cost_usd numeric(12,6) NOT NULL DEFAULT 0,
  input_ref text,
  output_ref text,
  error_code text,
  error_message text,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, workflow_execution_id) REFERENCES workflow_executions (org_id, id) ON DELETE CASCADE,
  CHECK (finished_at IS NULL OR finished_at >= started_at)
);
CREATE INDEX agent_executions_org_created_idx ON agent_executions (org_id, created_at DESC);
CREATE INDEX agent_executions_wfx_idx ON agent_executions (workflow_execution_id);

-- ---------------------------------------------------------------- campaigns and content

CREATE TABLE campaigns (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  brand_id uuid NOT NULL,
  name text NOT NULL,
  brief jsonb NOT NULL,
  objective text NOT NULL,
  languages text[] NOT NULL DEFAULT '{te}',
  timezone text NOT NULL DEFAULT 'Asia/Kolkata',
  start_date date NOT NULL,
  end_date date NOT NULL,
  budget_inr numeric(12,2) CHECK (budget_inr >= 0),
  status text NOT NULL DEFAULT 'draft' CHECK (status IN
    ('draft','researching','planning','active','paused','completed','cancelled')),
  workflow_execution_id uuid,
  created_by uuid REFERENCES users(id),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id),
  FOREIGN KEY (org_id, workflow_execution_id) REFERENCES workflow_executions (org_id, id),
  CHECK (end_date >= start_date)
);
CREATE INDEX campaigns_org_status_idx ON campaigns (org_id, status) WHERE deleted_at IS NULL;

CREATE TABLE content_items (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid NOT NULL,
  brand_id uuid NOT NULL,
  title text NOT NULL,
  format text NOT NULL CHECK (format IN ('short_video','long_video','image','carousel','text')),
  language text NOT NULL DEFAULT 'te',
  risk_tier text NOT NULL DEFAULT 'standard' CHECK (risk_tier IN ('low','standard','sensitive')),
  status text NOT NULL DEFAULT 'idea' CHECK (status IN
    ('idea','scripting','producing','qc','awaiting_approval','approved',
     'scheduled','published','rejected','archived')),
  contains_synthetic_media boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id),
  FOREIGN KEY (org_id, brand_id) REFERENCES brands (org_id, id)
);
CREATE INDEX content_items_campaign_idx ON content_items (org_id, campaign_id, status)
  WHERE deleted_at IS NULL;

CREATE TABLE media_assets (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid,
  asset_type text NOT NULL CHECK (asset_type IN ('video','image','audio','thumbnail','subtitle')),
  storage_key text NOT NULL,
  mime_type text NOT NULL,
  size_bytes bigint NOT NULL CHECK (size_bytes > 0),
  checksum_sha256 text NOT NULL,
  duration_ms integer,
  width integer,
  height integer,
  language text,
  source text NOT NULL CHECK (source IN ('generated','uploaded','stock','derived')),
  licence text NOT NULL,
  provider_id uuid REFERENCES api_providers(id),
  model text,
  parent_asset_id uuid,
  cost_inr numeric(12,4) NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  UNIQUE (org_id, storage_key),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, parent_asset_id) REFERENCES media_assets (org_id, id),
  CHECK (asset_type NOT IN ('video','audio') OR (duration_ms IS NOT NULL AND duration_ms > 0)),
  CHECK (source <> 'generated' OR provider_id IS NOT NULL)
);
CREATE INDEX media_assets_item_idx ON media_assets (content_item_id, asset_type)
  WHERE deleted_at IS NULL;

CREATE TABLE content_variants (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL,
  social_account_id uuid NOT NULL,
  platform text NOT NULL CHECK (platform IN
    ('youtube','instagram','facebook','linkedin','x','pinterest','threads','google_business')),
  title text,
  caption text,
  description text,
  tags text[] NOT NULL DEFAULT '{}',
  aspect_ratio text NOT NULL CHECK (aspect_ratio IN ('9:16','16:9','1:1','4:5')),
  primary_asset_id uuid,
  cover_asset_id uuid,
  platform_options jsonb NOT NULL DEFAULT '{}',
  content_hash text NOT NULL,  -- filled by trigger; ties an approval to exactly this content
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  UNIQUE (org_id, id),
  UNIQUE (content_item_id, social_account_id),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, social_account_id) REFERENCES social_accounts (org_id, id),
  FOREIGN KEY (org_id, primary_asset_id) REFERENCES media_assets (org_id, id),
  FOREIGN KEY (org_id, cover_asset_id) REFERENCES media_assets (org_id, id)
);

CREATE TABLE approval_requests (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL,
  content_variant_id uuid NOT NULL,
  content_hash text NOT NULL,  -- filled by trigger from the variant
  risk_tier text NOT NULL CHECK (risk_tier IN ('low','standard','sensitive')),
  reasons text[] NOT NULL DEFAULT '{}',
  requested_by uuid REFERENCES users(id),
  requested_by_agent_id uuid REFERENCES ai_agents(id),
  decision text NOT NULL DEFAULT 'pending' CHECK (decision IN
    ('pending','approved','rejected','changes_requested','auto_approved','expired')),
  decided_by uuid REFERENCES users(id),
  decided_at timestamptz,
  comments text,
  expires_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, content_variant_id) REFERENCES content_variants (org_id, id),
  CHECK (requested_by IS NOT NULL OR requested_by_agent_id IS NOT NULL),
  CHECK (decision <> 'auto_approved'),  -- MVP: a person approves every post
  CHECK (decision IN ('pending','expired')
         OR (decided_by IS NOT NULL AND decided_at IS NOT NULL))
);
CREATE INDEX approval_pending_idx ON approval_requests (org_id, created_at) WHERE decision = 'pending';
CREATE INDEX approval_variant_idx ON approval_requests (content_variant_id);

-- ---------------------------------------------------------------- publishing

CREATE TABLE publishing_jobs (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_variant_id uuid NOT NULL,
  social_account_id uuid NOT NULL,
  approval_request_id uuid,
  idempotency_key text NOT NULL,
  scheduled_at timestamptz NOT NULL,
  scheduled_tz text NOT NULL DEFAULT 'Asia/Kolkata',
  status text NOT NULL DEFAULT 'pending' CHECK (status IN
    ('pending','awaiting_approval','scheduled','paused','uploading','processing',
     'published','failed','cancelled')),
  attempt_count integer NOT NULL DEFAULT 0,
  max_attempts integer NOT NULL DEFAULT 5,
  next_retry_at timestamptz,
  external_post_id text,
  external_url text,
  last_error_code text,
  last_error text,
  published_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  UNIQUE (org_id, idempotency_key),
  FOREIGN KEY (org_id, content_variant_id) REFERENCES content_variants (org_id, id),
  FOREIGN KEY (org_id, social_account_id) REFERENCES social_accounts (org_id, id),
  FOREIGN KEY (org_id, approval_request_id) REFERENCES approval_requests (org_id, id),
  CHECK (attempt_count BETWEEN 0 AND max_attempts),
  CHECK (status <> 'published' OR (external_post_id IS NOT NULL AND published_at IS NOT NULL)),
  CHECK (status NOT IN ('scheduled','uploading','processing','published')
         OR approval_request_id IS NOT NULL)
);
CREATE UNIQUE INDEX publishing_jobs_one_live_idx ON publishing_jobs (content_variant_id)
  WHERE status NOT IN ('failed','cancelled');
CREATE INDEX publishing_jobs_due_idx ON publishing_jobs (scheduled_at) WHERE status = 'scheduled';

CREATE TABLE publishing_history (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  publishing_job_id uuid NOT NULL,
  attempt_no integer NOT NULL,
  from_status text,
  to_status text NOT NULL,
  http_status integer,
  error_code text,
  detail text,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, publishing_job_id) REFERENCES publishing_jobs (org_id, id)
);
CREATE INDEX publishing_history_job_idx ON publishing_history (publishing_job_id, occurred_at);

-- Kill switch. One global row, plus optional rows per organisation and per account.
CREATE TABLE publishing_controls (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  scope text NOT NULL CHECK (scope IN ('global','tenant','account')),
  org_id uuid REFERENCES organizations(id) ON DELETE CASCADE,  -- NULL = global
  social_account_id uuid,
  paused boolean NOT NULL DEFAULT false,
  reason text,
  paused_by uuid REFERENCES users(id),
  paused_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE NULLS NOT DISTINCT (scope, org_id, social_account_id),
  FOREIGN KEY (org_id, social_account_id) REFERENCES social_accounts (org_id, id) ON DELETE CASCADE,
  CHECK (
    (scope = 'global'  AND org_id IS NULL     AND social_account_id IS NULL) OR
    (scope = 'tenant'  AND org_id IS NOT NULL AND social_account_id IS NULL) OR
    (scope = 'account' AND org_id IS NOT NULL AND social_account_id IS NOT NULL))
);

-- ---------------------------------------------------------------- analytics, cost, audit

-- A metric the platform does not provide stays NULL. It is never stored as 0.
CREATE TABLE analytics_snapshots (
  id uuid NOT NULL DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  publishing_job_id uuid NOT NULL,
  platform text NOT NULL,
  captured_at timestamptz NOT NULL,
  views bigint,
  impressions bigint,
  reach bigint,
  likes bigint,
  comments bigint,
  shares bigint,
  saves bigint,
  watch_time_seconds bigint,
  avg_view_duration_seconds numeric(10,2),
  followers_gained integer,
  raw jsonb,
  PRIMARY KEY (id, captured_at),
  UNIQUE (publishing_job_id, captured_at),
  FOREIGN KEY (org_id, publishing_job_id) REFERENCES publishing_jobs (org_id, id)
) PARTITION BY RANGE (captured_at);
CREATE INDEX analytics_org_time_idx ON analytics_snapshots (org_id, captured_at DESC);

CREATE TABLE cost_transactions (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid,
  content_item_id uuid,
  agent_execution_id uuid,
  provider_id uuid REFERENCES api_providers(id),
  category text NOT NULL CHECK (category IN
    ('llm','tts','stt','image','video','avatar','render','storage','platform_api','other')),
  entry_type text NOT NULL DEFAULT 'charge' CHECK (entry_type IN ('charge','refund','adjustment')),
  amount_inr numeric(14,4) NOT NULL,
  amount_usd numeric(14,6),
  fx_rate numeric(10,4),
  units numeric(18,4),
  unit_name text,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, agent_execution_id) REFERENCES agent_executions (org_id, id),
  CHECK (entry_type <> 'charge' OR amount_inr >= 0)
);
CREATE INDEX cost_org_time_idx ON cost_transactions (org_id, occurred_at DESC);
CREATE INDEX cost_campaign_idx ON cost_transactions (campaign_id, category);

CREATE TABLE audit_logs (
  id uuid NOT NULL DEFAULT uuidv7(),
  seq bigint GENERATED ALWAYS AS IDENTITY,
  org_id uuid NOT NULL REFERENCES organizations(id),
  actor_type text NOT NULL CHECK (actor_type IN ('user','agent','system')),
  actor_user_id uuid,
  actor_agent_id uuid,
  action text NOT NULL,
  entity_type text NOT NULL,
  entity_id uuid,
  before_data jsonb,
  after_data jsonb,
  ip_address inet,
  request_id text,
  prev_hash text,
  row_hash text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (id, created_at)
) PARTITION BY RANGE (created_at);
CREATE INDEX audit_entity_idx ON audit_logs (org_id, entity_type, entity_id, created_at DESC);
CREATE INDEX audit_chain_idx ON audit_logs (org_id, seq DESC);

-- Monthly partitions to the end of 2027. The default partition catches anything later.
DO $$
DECLARE t text; m date;
BEGIN
  FOREACH t IN ARRAY ARRAY['analytics_snapshots','audit_logs'] LOOP
    m := DATE '2026-12-01';
    WHILE m < DATE '2028-01-01' LOOP
      EXECUTE format(
        'CREATE TABLE %I PARTITION OF %I FOR VALUES FROM (%L) TO (%L)',
        t || to_char(m, '_YYYY_MM'), t,
        m::text || ' 00:00+05:30', (m + interval '1 month')::date::text || ' 00:00+05:30');
      m := (m + interval '1 month')::date;
    END LOOP;
    EXECUTE format('CREATE TABLE %I PARTITION OF %I DEFAULT', t || '_default', t);
  END LOOP;
END $$;

-- ---------------------------------------------------------------- safety rules in the database

-- Audit log: each row carries the hash of the row before it, so edits can be detected.
CREATE FUNCTION audit_row_hash(l audit_logs) RETURNS text LANGUAGE sql STABLE AS $$
  SELECT encode(sha256(convert_to(jsonb_build_array(
    l.prev_hash, l.org_id, l.actor_type, l.actor_user_id, l.actor_agent_id, l.action,
    l.entity_type, l.entity_id, l.before_data, l.after_data, host(l.ip_address), l.request_id,
    extract(epoch FROM l.created_at))::text, 'UTF8')), 'hex')
$$;

CREATE FUNCTION audit_logs_chain() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  PERFORM pg_advisory_xact_lock(hashtextextended('audit:' || NEW.org_id::text, 0));
  -- Taken after the lock, so seq follows the order of the chain.
  NEW.seq := nextval(pg_get_serial_sequence('audit_logs', 'seq'));
  SELECT row_hash INTO NEW.prev_hash FROM audit_logs
    WHERE org_id = NEW.org_id ORDER BY seq DESC LIMIT 1;
  NEW.row_hash := audit_row_hash(NEW);
  RETURN NEW;
END $$;
CREATE TRIGGER audit_logs_chain BEFORE INSERT ON audit_logs
  FOR EACH ROW EXECUTE FUNCTION audit_logs_chain();

CREATE TRIGGER audit_logs_immutable BEFORE UPDATE OR DELETE ON audit_logs
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER cost_transactions_immutable BEFORE UPDATE OR DELETE ON cost_transactions
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER publishing_history_immutable BEFORE UPDATE OR DELETE ON publishing_history
  FOR EACH ROW EXECUTE FUNCTION forbid_change();

-- The file behind an asset never changes. New content means a new asset row.
CREATE FUNCTION guard_media_asset() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF (NEW.org_id, NEW.storage_key, NEW.checksum_sha256)
     IS DISTINCT FROM (OLD.org_id, OLD.storage_key, OLD.checksum_sha256) THEN
    RAISE EXCEPTION 'media asset files are immutable; create a new asset';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER media_assets_guard BEFORE UPDATE ON media_assets
  FOR EACH ROW EXECUTE FUNCTION guard_media_asset();

CREATE FUNCTION guard_content_variant() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE item content_items%ROWTYPE; account_platform text;
BEGIN
  SELECT platform INTO account_platform FROM social_accounts
    WHERE org_id = NEW.org_id AND id = NEW.social_account_id;
  IF account_platform IS DISTINCT FROM NEW.platform THEN
    RAISE EXCEPTION 'variant platform does not match its social account';
  END IF;

  NEW.content_hash := encode(sha256(convert_to(jsonb_build_array(
    NEW.content_item_id, NEW.social_account_id, NEW.platform, NEW.title, NEW.caption,
    NEW.description, NEW.tags, NEW.aspect_ratio, NEW.primary_asset_id, NEW.cover_asset_id,
    NEW.platform_options)::text, 'UTF8')), 'hex');

  IF TG_OP = 'UPDATE' AND NEW.content_hash <> OLD.content_hash AND EXISTS (
       SELECT 1 FROM publishing_jobs
       WHERE content_variant_id = OLD.id AND status IN ('uploading','processing','published')) THEN
    RAISE EXCEPTION 'content is being published or already published and cannot be edited';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER content_variants_guard BEFORE INSERT OR UPDATE ON content_variants
  FOR EACH ROW EXECUTE FUNCTION guard_content_variant();

-- Editing approved content cancels the approval and takes the post out of the schedule.
CREATE FUNCTION expire_approvals_on_edit() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  UPDATE publishing_jobs SET status = 'awaiting_approval', approval_request_id = NULL
    WHERE content_variant_id = NEW.id AND status IN ('pending','awaiting_approval','scheduled','paused');
  UPDATE approval_requests SET decision = 'expired'
    WHERE content_variant_id = NEW.id AND decision IN ('pending','approved');
  RETURN NULL;
END $$;
CREATE TRIGGER content_variants_expire_approvals AFTER UPDATE ON content_variants
  FOR EACH ROW WHEN (OLD.content_hash IS DISTINCT FROM NEW.content_hash)
  EXECUTE FUNCTION expire_approvals_on_edit();

CREATE FUNCTION guard_approval() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v content_variants%ROWTYPE;
BEGIN
  SELECT * INTO v FROM content_variants
    WHERE org_id = NEW.org_id AND id = NEW.content_variant_id FOR SHARE;
  IF NOT FOUND OR v.content_item_id <> NEW.content_item_id THEN
    RAISE EXCEPTION 'approval must name a variant of its content item';
  END IF;

  IF TG_OP = 'INSERT' THEN
    IF NEW.decision <> 'pending' THEN
      RAISE EXCEPTION 'an approval request must start as pending';
    END IF;
    NEW.content_hash := v.content_hash;
    RETURN NEW;
  END IF;

  IF (NEW.org_id, NEW.content_item_id, NEW.content_variant_id, NEW.content_hash, NEW.risk_tier)
     IS DISTINCT FROM
     (OLD.org_id, OLD.content_item_id, OLD.content_variant_id, OLD.content_hash, OLD.risk_tier) THEN
    RAISE EXCEPTION 'an approval request cannot be moved to other content';
  END IF;
  IF OLD.decision <> 'pending' THEN
    IF NEW.decision <> OLD.decision AND NOT (OLD.decision = 'approved' AND NEW.decision = 'expired') THEN
      RAISE EXCEPTION 'an approval decision is final';
    END IF;
    IF (NEW.decided_by, NEW.decided_at) IS DISTINCT FROM (OLD.decided_by, OLD.decided_at) THEN
      RAISE EXCEPTION 'an approval decision is final';
    END IF;
  END IF;
  IF NEW.decision = 'approved' AND OLD.decision = 'pending' THEN
    IF v.content_hash <> NEW.content_hash THEN
      RAISE EXCEPTION 'content changed after this approval was requested';
    END IF;
    IF NEW.expires_at IS NOT NULL AND NEW.expires_at <= now() THEN
      RAISE EXCEPTION 'approval request has expired';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER approval_requests_guard BEFORE INSERT OR UPDATE ON approval_requests
  FOR EACH ROW EXECUTE FUNCTION guard_approval();

-- Nothing is scheduled or sent without a person's approval of exactly this content.
CREATE FUNCTION guard_publishing_job() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v content_variants%ROWTYPE; a approval_requests%ROWTYPE;
BEGIN
  IF TG_OP = 'UPDATE' THEN
    IF OLD.status IN ('published','cancelled') AND NEW.status <> OLD.status THEN
      RAISE EXCEPTION 'a % publishing job cannot change status', OLD.status;
    END IF;
    IF (NEW.org_id, NEW.content_variant_id, NEW.social_account_id)
       IS DISTINCT FROM (OLD.org_id, OLD.content_variant_id, OLD.social_account_id) THEN
      RAISE EXCEPTION 'a publishing job cannot be moved to other content or another account';
    END IF;
  END IF;

  IF NEW.status IN ('scheduled','uploading','processing','published') THEN
    SELECT * INTO v FROM content_variants
      WHERE org_id = NEW.org_id AND id = NEW.content_variant_id FOR SHARE;
    IF NOT FOUND OR v.social_account_id <> NEW.social_account_id THEN
      RAISE EXCEPTION 'publishing job account does not match its content';
    END IF;
    SELECT * INTO a FROM approval_requests
      WHERE org_id = NEW.org_id AND id = NEW.approval_request_id FOR SHARE;
    IF NOT FOUND OR a.decision <> 'approved' OR a.decided_by IS NULL
       OR a.content_variant_id <> NEW.content_variant_id
       OR a.content_hash <> v.content_hash THEN
      RAISE EXCEPTION 'publishing refused: no valid approval for this content';
    END IF;
  END IF;

  IF NEW.status = 'uploading' AND (TG_OP = 'INSERT' OR OLD.status <> 'uploading') AND EXISTS (
       SELECT 1 FROM publishing_controls c WHERE c.paused AND (
         c.scope = 'global'
         OR (c.scope = 'tenant' AND c.org_id = NEW.org_id)
         OR (c.scope = 'account' AND c.social_account_id = NEW.social_account_id))) THEN
    RAISE EXCEPTION 'publishing refused: the kill switch is on';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER publishing_jobs_guard BEFORE INSERT OR UPDATE ON publishing_jobs
  FOR EACH ROW EXECUTE FUNCTION guard_publishing_job();

DO $$
DECLARE t text;
BEGIN
  FOR t IN
    SELECT c.table_name FROM information_schema.columns c
    WHERE c.table_schema = 'public' AND c.column_name = 'updated_at'
  LOOP
    EXECUTE format('CREATE TRIGGER set_updated_at BEFORE UPDATE ON %I
      FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t);
  END LOOP;
END $$;

-- ---------------------------------------------------------------- seed data (before RLS is enabled)

INSERT INTO roles (key, name) VALUES
  ('owner','Owner'), ('admin','Admin'), ('editor','Editor'), ('approver','Approver'), ('viewer','Viewer');

INSERT INTO permissions (key, description) VALUES
  ('members.manage',   'Add people and change their roles'),
  ('accounts.connect', 'Connect and disconnect social accounts'),
  ('brand.edit',       'Edit the brand kit'),
  ('campaign.create',  'Create campaigns'),
  ('content.edit',     'Edit content'),
  ('content.approve',  'Approve or reject content'),
  ('publish.schedule', 'Schedule approved content'),
  ('publish.pause',    'Use the kill switch'),
  ('budget.manage',    'Change spending limits'),
  ('analytics.view',   'View analytics and cost');

INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r JOIN permissions p ON
     r.key IN ('owner','admin')
  OR (r.key = 'editor'   AND p.key IN ('brand.edit','campaign.create','content.edit','analytics.view'))
  OR (r.key = 'approver' AND p.key IN ('content.approve','publish.schedule','publish.pause','analytics.view'))
  OR (r.key = 'viewer'   AND p.key = 'analytics.view');

INSERT INTO ai_agents (code, name) VALUES
  ('A01','Master Orchestrator'), ('A04','Content Strategy'), ('A05','Content Writing'),
  ('A06','Video Production'), ('A07','Voice & Audio'), ('A08','Graphic Design'),
  ('A09','SEO & Discoverability'), ('A10','Platform Optimization'),
  ('A11','Publishing & Scheduling'), ('A12','Analytics'), ('A14','Brand Guardian'),
  ('A16','Compliance & Policy'), ('A17','Quality Control'), ('A23','Cost & Budget Controller');

INSERT INTO publishing_controls (scope) VALUES ('global');

-- ---------------------------------------------------------------- tenant isolation

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY[
    'brands','brand_guidelines','social_accounts','oauth_connections','workflow_executions',
    'agent_executions','campaigns','content_items','media_assets','content_variants',
    'approval_requests','publishing_jobs','publishing_history','analytics_snapshots',
    'cost_transactions','audit_logs','memberships']
  LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON %I
      USING (org_id = current_org_id()) WITH CHECK (org_id = current_org_id())', t);
  END LOOP;

  -- Shared rows (org_id IS NULL) are readable by every tenant and writable by none.
  FOREACH t IN ARRAY ARRAY['roles','workflows','publishing_controls'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON %I
      USING (org_id = current_org_id()) WITH CHECK (org_id = current_org_id())', t);
    EXECUTE format('CREATE POLICY shared_rows ON %I FOR SELECT USING (org_id IS NULL)', t);
  END LOOP;
END $$;

ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations FORCE ROW LEVEL SECURITY;
CREATE POLICY tenant_isolation ON organizations
  USING (id = current_org_id()) WITH CHECK (id = current_org_id());

-- At login the tenant is not known yet, so a user may read their own memberships.
CREATE POLICY own_memberships ON memberships FOR SELECT USING (user_id = current_user_id());

-- ---------------------------------------------------------------- rights of the application role

-- Partitions get no grants: reading one directly would bypass the policy on its parent.
GRANT USAGE ON SCHEMA public TO teamlink_app;
GRANT SELECT ON permissions, role_permissions, ai_agents, api_providers TO teamlink_app;
GRANT SELECT, INSERT, UPDATE ON user_sessions, users TO teamlink_app;
GRANT SELECT, UPDATE ON organizations TO teamlink_app;
GRANT SELECT, INSERT, UPDATE ON
  roles, memberships, brands, brand_guidelines, social_accounts, oauth_connections, workflows,
  workflow_executions, agent_executions, campaigns, content_items, media_assets, content_variants,
  approval_requests, publishing_jobs, publishing_controls TO teamlink_app;
GRANT DELETE ON oauth_connections, analytics_snapshots TO teamlink_app;
GRANT SELECT, INSERT ON
  publishing_history, analytics_snapshots, cost_transactions, audit_logs TO teamlink_app;
GRANT USAGE ON SEQUENCE audit_logs_seq_seq TO teamlink_app;
