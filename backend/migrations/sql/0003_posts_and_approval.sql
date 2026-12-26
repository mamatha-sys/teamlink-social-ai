-- Milestone 2: scripts and captions, their checks, and a person's approval of the words.

-- Every version of a post's words. A version is never changed; an edit is a new version.
CREATE TABLE scripts (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL,
  version int NOT NULL CHECK (version > 0),
  language text NOT NULL CHECK (language IN ('te','en')),
  body jsonb NOT NULL,
  is_mock boolean NOT NULL,
  created_by uuid REFERENCES users(id),             -- a person wrote this version
  created_by_agent_id uuid REFERENCES ai_agents(id), -- or an agent did
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  UNIQUE (content_item_id, version),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  CHECK (num_nonnulls(created_by, created_by_agent_id) = 1)
);

CREATE TABLE qc_reports (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL,
  script_id uuid NOT NULL UNIQUE,
  score int NOT NULL CHECK (score BETWEEN 0 AND 100),
  passed boolean NOT NULL,
  report jsonb NOT NULL,
  is_mock boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, script_id) REFERENCES scripts (org_id, id)
);

-- What a person must read and confirm before the words can be approved.
CREATE TABLE content_flags (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  content_item_id uuid NOT NULL,
  script_id uuid NOT NULL,
  kind text NOT NULL CHECK (kind IN ('claim','policy')),
  quote text NOT NULL,
  reason text NOT NULL,
  confirmed_by uuid REFERENCES users(id),
  confirmed_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (script_id, kind, quote),
  FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id),
  FOREIGN KEY (org_id, script_id) REFERENCES scripts (org_id, id),
  CHECK (num_nonnulls(confirmed_by, confirmed_at) <> 1)
);

ALTER TABLE content_items
  ADD COLUMN run_no int NOT NULL DEFAULT 1,
  ADD COLUMN error_code text,
  -- What the next version must fix, and how often the checks sent it back by themselves.
  ADD COLUMN feedback text,
  ADD COLUMN auto_revisions int NOT NULL DEFAULT 0;

ALTER TABLE agent_executions ADD COLUMN content_item_id uuid;
ALTER TABLE agent_executions
  ADD FOREIGN KEY (org_id, content_item_id) REFERENCES content_items (org_id, id);

-- Words are written before an account is connected. Publishing still needs the account.
ALTER TABLE content_variants ALTER COLUMN social_account_id DROP NOT NULL;
ALTER TABLE content_variants ADD COLUMN script_id uuid;
ALTER TABLE content_variants
  ADD FOREIGN KEY (org_id, script_id) REFERENCES scripts (org_id, id);
CREATE UNIQUE INDEX content_variants_draft_idx ON content_variants (content_item_id, platform)
  WHERE social_account_id IS NULL;

-- 'words': the text only, before the picture or video exists. It can never be published.
ALTER TABLE approval_requests
  ADD COLUMN covers text NOT NULL DEFAULT 'post' CHECK (covers IN ('words','post'));

CREATE OR REPLACE FUNCTION guard_content_variant() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE account_platform text;
BEGIN
  IF NEW.social_account_id IS NOT NULL THEN
    SELECT platform INTO account_platform FROM social_accounts
      WHERE org_id = NEW.org_id AND id = NEW.social_account_id;
    IF account_platform IS DISTINCT FROM NEW.platform THEN
      RAISE EXCEPTION 'variant platform does not match its social account';
    END IF;
  END IF;

  -- The script is part of the content: a new voice-over or slide text needs a new approval.
  NEW.content_hash := encode(sha256(convert_to(jsonb_build_array(
    NEW.content_item_id, NEW.social_account_id, NEW.platform, NEW.title, NEW.caption,
    NEW.description, NEW.tags, NEW.aspect_ratio, NEW.primary_asset_id, NEW.cover_asset_id,
    NEW.platform_options, NEW.script_id)::text, 'UTF8')), 'hex');

  IF TG_OP = 'UPDATE' AND NEW.content_hash <> OLD.content_hash AND EXISTS (
       SELECT 1 FROM publishing_jobs
       WHERE content_variant_id = OLD.id AND status IN ('uploading','processing','published')) THEN
    RAISE EXCEPTION 'content is being published or already published and cannot be edited';
  END IF;
  RETURN NEW;
END $$;

CREATE FUNCTION guard_approval_words() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE script uuid;
BEGIN
  IF NEW.covers <> OLD.covers THEN
    RAISE EXCEPTION 'what an approval covers cannot be changed';
  END IF;
  IF NEW.decision = 'approved' AND OLD.decision <> 'approved' THEN
    SELECT script_id INTO script FROM content_variants
      WHERE org_id = NEW.org_id AND id = NEW.content_variant_id;
    IF EXISTS (SELECT 1 FROM content_flags WHERE org_id = NEW.org_id
                 AND script_id = script AND confirmed_by IS NULL) THEN
      RAISE EXCEPTION 'approval refused: a flag has not been confirmed by a person';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER approval_requests_guard_words BEFORE UPDATE ON approval_requests
  FOR EACH ROW EXECUTE FUNCTION guard_approval_words();

CREATE FUNCTION guard_publish_scope() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.status IN ('scheduled','uploading','processing','published') THEN
    -- social_account_id may be empty now, and NULL passes the comparison in the older check.
    IF NOT EXISTS (SELECT 1 FROM content_variants v WHERE v.org_id = NEW.org_id
         AND v.id = NEW.content_variant_id AND v.social_account_id = NEW.social_account_id) THEN
      RAISE EXCEPTION 'publishing job account does not match its content';
    END IF;
    IF EXISTS (SELECT 1 FROM approval_requests a WHERE a.org_id = NEW.org_id
         AND a.id = NEW.approval_request_id AND a.covers <> 'post') THEN
      RAISE EXCEPTION 'publishing refused: only the words were approved';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER publishing_jobs_guard_scope BEFORE INSERT OR UPDATE ON publishing_jobs
  FOR EACH ROW EXECUTE FUNCTION guard_publish_scope();

CREATE TRIGGER scripts_immutable BEFORE UPDATE OR DELETE ON scripts
  FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER qc_reports_immutable BEFORE UPDATE OR DELETE ON qc_reports
  FOR EACH ROW EXECUTE FUNCTION forbid_change();

INSERT INTO api_providers (key, category, adapter_class) VALUES
  ('gemini', 'llm', 'app.providers.gemini');

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['scripts','qc_reports','content_flags'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON %I
      USING (org_id = current_org_id()) WITH CHECK (org_id = current_org_id())', t);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO teamlink_app', t);
  END LOOP;
END $$;
GRANT UPDATE (confirmed_by, confirmed_at) ON content_flags TO teamlink_app;
