-- Milestones 5 and 6: connected accounts, publishing by a separate component, and results.

ALTER TABLE social_accounts
  -- A test account never reaches a real platform, and a real account never uses a mock adapter.
  ADD COLUMN is_mock boolean NOT NULL DEFAULT false,
  ADD COLUMN checked_at timestamptz;

-- One account per platform and brand, so it is always clear where a post goes.
CREATE UNIQUE INDEX social_accounts_brand_platform_uq
  ON social_accounts (brand_id, platform) WHERE deleted_at IS NULL;

-- What has been done so far on the platform. It is saved before every step that cannot be undone.
ALTER TABLE publishing_jobs
  ADD COLUMN publish_state jsonb NOT NULL DEFAULT '{}',
  -- A person did what the platform's API cannot do.
  ADD COLUMN manual_done boolean NOT NULL DEFAULT false;

ALTER TABLE analytics_snapshots ADD COLUMN is_mock boolean NOT NULL DEFAULT false;

-- ---------------------------------------------------------------- only the publisher publishes

CREATE FUNCTION guard_publisher_only() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE sending CONSTANT text[] := ARRAY['uploading','processing','published'];
BEGIN
  IF TG_OP = 'UPDATE' AND NEW.status = 'published' AND OLD.status = 'published'
     AND to_jsonb(NEW) - 'manual_done' - 'updated_at' = to_jsonb(OLD) - 'manual_done' - 'updated_at' THEN
    RETURN NEW;  -- noting that the manual step is done changes nothing about the publishing
  END IF;
  IF current_user <> 'teamlink_publisher' AND (NEW.status = ANY(sending)
       OR (TG_OP = 'UPDATE' AND OLD.status = ANY(sending))) THEN
    RAISE EXCEPTION 'publishing refused: only the publisher may do this';
  END IF;
  -- The first post on an account goes out only after a person has said so.
  IF NEW.status = 'uploading' AND NOT EXISTS (
       SELECT 1 FROM social_accounts a WHERE a.org_id = NEW.org_id AND a.id = NEW.social_account_id
         AND a.deleted_at IS NULL AND a.status = 'connected'
         AND a.first_publish_approved_at IS NOT NULL) THEN
    RAISE EXCEPTION 'publishing refused: the account is not ready';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER publishing_jobs_guard_publisher BEFORE INSERT OR UPDATE ON publishing_jobs
  FOR EACH ROW EXECUTE FUNCTION guard_publisher_only();

GRANT USAGE ON SCHEMA public TO teamlink_publisher;
GRANT SELECT ON
  content_variants, content_items, media_assets, scripts, social_accounts, approval_requests,
  publishing_controls, publishing_jobs, publishing_history, oauth_connections, campaigns,
  analytics_snapshots TO teamlink_publisher;
GRANT UPDATE (status, attempt_count, next_retry_at, external_post_id, external_url,
  last_error_code, last_error, published_at, publish_state, updated_at)
  ON publishing_jobs TO teamlink_publisher;
GRANT INSERT ON publishing_history, analytics_snapshots TO teamlink_publisher;
GRANT UPDATE (status, updated_at) ON content_items TO teamlink_publisher;
GRANT UPDATE (status, checked_at, updated_at) ON social_accounts TO teamlink_publisher;
GRANT UPDATE (access_token_ciphertext, refresh_token_ciphertext, wrapped_dek, kms_key_id,
  access_expires_at, last_refreshed_at, status, updated_at) ON oauth_connections
  TO teamlink_publisher;
-- PostgreSQL asks for an UPDATE right before it lets anyone lock a row for reading.
GRANT UPDATE (updated_at) ON content_variants, approval_requests TO teamlink_publisher;

-- The app stores a token once, when an account is connected. After that it cannot read it.
REVOKE SELECT, UPDATE ON oauth_connections FROM teamlink_app;
GRANT SELECT (id, org_id, social_account_id, provider, scopes, access_expires_at,
  refresh_expires_at, status, last_refreshed_at, connected_by, created_at)
  ON oauth_connections TO teamlink_app;

-- ---------------------------------------------------------------- what the publisher does next

-- The publisher works for every tenant, but only learns which jobs are due. It then reads each
-- job inside that tenant.
CREATE FUNCTION due_publishing_jobs() RETURNS TABLE (org_id uuid, job_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT j.org_id, j.id FROM publishing_jobs j
    WHERE ((j.status = 'scheduled' AND j.scheduled_at <= now())
           OR j.status IN ('uploading','processing'))
      AND coalesce(j.next_retry_at, '-infinity') <= now()
      AND NOT EXISTS (SELECT 1 FROM publishing_controls c WHERE c.paused AND (
         c.scope = 'global'
         OR (c.scope = 'tenant' AND c.org_id = j.org_id)
         OR (c.scope = 'account' AND c.social_account_id = j.social_account_id)))
    ORDER BY j.scheduled_at LIMIT 20
$$;

-- Hourly for two days, daily for a month, then weekly.
CREATE FUNCTION due_metrics() RETURNS TABLE (org_id uuid, job_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT j.org_id, j.id FROM publishing_jobs j
    JOIN social_accounts a ON a.id = j.social_account_id
    LEFT JOIN LATERAL (SELECT max(captured_at) AS at FROM analytics_snapshots s
      WHERE s.publishing_job_id = j.id) last ON true
    WHERE j.status = 'published' AND a.status = 'connected' AND a.deleted_at IS NULL
      AND coalesce(last.at, j.published_at) < now() - CASE
        WHEN last.at IS NULL THEN interval '1 minute'
        WHEN j.published_at > now() - interval '48 hours' THEN interval '1 hour'
        WHEN j.published_at > now() - interval '30 days' THEN interval '1 day'
        ELSE interval '7 days' END
    ORDER BY last.at NULLS FIRST LIMIT 20
$$;

CREATE FUNCTION due_account_checks() RETURNS TABLE (org_id uuid, account_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT a.org_id, a.id FROM social_accounts a
    WHERE a.status = 'connected' AND a.deleted_at IS NULL AND NOT a.is_mock
      AND coalesce(a.checked_at, a.created_at) < now() - interval '1 day' LIMIT 20
$$;

REVOKE ALL ON FUNCTION due_publishing_jobs(), due_metrics(), due_account_checks() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION due_publishing_jobs(), due_metrics(), due_account_checks()
  TO teamlink_publisher;

-- The month of the budget begins at midnight in India.
CREATE FUNCTION month_start() RETURNS timestamptz LANGUAGE sql STABLE AS $$
  SELECT date_trunc('month', now(), 'Asia/Kolkata')
$$;
