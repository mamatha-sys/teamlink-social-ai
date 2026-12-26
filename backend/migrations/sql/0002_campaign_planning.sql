-- Milestone 1: brief, strategy and calendar, and the money rules every paid call must pass.

ALTER TABLE campaigns DROP CONSTRAINT campaigns_status_check;
ALTER TABLE campaigns ADD CONSTRAINT campaigns_status_check CHECK (status IN
  ('draft','reading_brief','brief_review','planning','plan_review',
   'active','paused','completed','cancelled'));
ALTER TABLE campaigns
  ADD COLUMN risk_tier text NOT NULL DEFAULT 'standard' CHECK (risk_tier IN ('low','standard','sensitive')),
  ADD COLUMN platforms text[] NOT NULL DEFAULT '{youtube,instagram,facebook}'
    CHECK (platforms <@ '{youtube,instagram,facebook}' AND cardinality(platforms) > 0),
  ADD COLUMN posts_per_week int NOT NULL DEFAULT 3 CHECK (posts_per_week BETWEEN 1 AND 7),
  ADD COLUMN post_time time NOT NULL DEFAULT '19:00',
  -- Goes up each time a person asks for new work, so a retry inside one run reuses its results.
  ADD COLUMN run_no int NOT NULL DEFAULT 1,
  ADD COLUMN error_code text;

-- Each plan the strategist wrote, and what a person decided about it.
CREATE TABLE campaign_plans (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid NOT NULL,
  version int NOT NULL CHECK (version > 0),
  strategy jsonb NOT NULL,
  is_mock boolean NOT NULL,
  decision text NOT NULL DEFAULT 'pending' CHECK (decision IN ('pending','approved','changes_requested')),
  comments text,
  decided_by uuid REFERENCES users(id),
  decided_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  UNIQUE (campaign_id, version),
  FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id),
  CHECK (decision = 'pending' OR (decided_by IS NOT NULL AND decided_at IS NOT NULL)),
  CHECK (decision <> 'changes_requested' OR length(trim(comments)) > 0)
);
CREATE UNIQUE INDEX campaign_plans_one_open_idx ON campaign_plans (campaign_id) WHERE decision = 'pending';

CREATE TABLE content_ideas (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid NOT NULL,
  plan_id uuid NOT NULL,
  topic text NOT NULL,
  angle text NOT NULL,
  pillar text NOT NULL,
  format text NOT NULL CHECK (format IN ('short_video','image','carousel')),
  language text NOT NULL CHECK (language IN ('te','en')),
  source_agent_id uuid REFERENCES ai_agents(id),
  status text NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed','selected','skipped','replaced')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id),
  FOREIGN KEY (org_id, plan_id) REFERENCES campaign_plans (org_id, id)
);
CREATE INDEX content_ideas_plan_idx ON content_ideas (plan_id);

-- One row per platform. A piece that goes to three platforms has three rows with one idea.
CREATE TABLE content_calendar_items (
  id uuid PRIMARY KEY DEFAULT uuidv7(),
  org_id uuid NOT NULL REFERENCES organizations(id),
  campaign_id uuid NOT NULL,
  content_idea_id uuid NOT NULL,
  planned_date date NOT NULL,
  slot_time time NOT NULL,
  platform text NOT NULL CHECK (platform IN ('youtube','instagram','facebook')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (org_id, id),
  UNIQUE (campaign_id, planned_date, slot_time, platform) DEFERRABLE,
  UNIQUE (content_idea_id, platform),
  FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id),
  FOREIGN KEY (org_id, content_idea_id) REFERENCES content_ideas (org_id, id)
);

ALTER TABLE content_items ADD COLUMN content_idea_id uuid UNIQUE;
ALTER TABLE content_items ADD FOREIGN KEY (org_id, content_idea_id) REFERENCES content_ideas (org_id, id);

-- What an agent did, with enough detail to reuse a finished result instead of paying again.
ALTER TABLE agent_executions
  ADD COLUMN campaign_id uuid,
  ADD COLUMN prompt_version text,
  ADD COLUMN is_mock boolean NOT NULL DEFAULT false,
  ADD COLUMN output jsonb,
  -- The most this call can cost. Counts against the caps while the call is running.
  ADD COLUMN reserved_inr numeric(12,4) NOT NULL DEFAULT 0 CHECK (reserved_inr >= 0),
  ADD CONSTRAINT paid_calls_reserve_money
    CHECK (api_provider_id IS NULL OR is_mock OR reserved_inr > 0),
  ADD FOREIGN KEY (org_id, campaign_id) REFERENCES campaigns (org_id, id);
CREATE UNIQUE INDEX agent_executions_running_idx ON agent_executions (campaign_id, node_key)
  WHERE status = 'running';
CREATE UNIQUE INDEX agent_executions_succeeded_idx ON agent_executions (campaign_id, node_key)
  WHERE status = 'succeeded';

-- The last line of defence for the caps: no paid call may start without a reservation that fits.
CREATE FUNCTION guard_spend() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE cap_campaign numeric; cap_month numeric; used numeric; month_start timestamptz;
BEGIN
  IF NEW.reserved_inr = 0 THEN RETURN NEW; END IF;
  PERFORM pg_advisory_xact_lock(hashtextextended('spend:' || NEW.org_id::text, 0));

  SELECT coalesce((settings->>'monthly_cap_inr')::numeric, 10000) INTO cap_month
    FROM organizations WHERE id = NEW.org_id;
  month_start := date_trunc('month', now(), 'Asia/Kolkata');
  -- Spent and reserved are read in one statement. In two, a call that finishes in between
  -- would be missing from both.
  SELECT (SELECT coalesce(sum(amount_inr), 0) FROM cost_transactions
            WHERE org_id = NEW.org_id AND occurred_at >= month_start)
       + (SELECT coalesce(sum(reserved_inr), 0) FROM agent_executions
            WHERE org_id = NEW.org_id AND status = 'running')
    INTO used;
  IF used + NEW.reserved_inr > cap_month THEN
    RAISE EXCEPTION 'monthly budget cap reached' USING ERRCODE = 'TL001';
  END IF;

  IF NEW.campaign_id IS NOT NULL THEN
    SELECT least(coalesce(c.budget_inr, 'Infinity'), coalesce((o.settings->>'campaign_cap_inr')::numeric, 3000))
      INTO cap_campaign FROM campaigns c JOIN organizations o ON o.id = c.org_id
      WHERE c.org_id = NEW.org_id AND c.id = NEW.campaign_id;
    SELECT (SELECT coalesce(sum(amount_inr), 0) FROM cost_transactions
              WHERE org_id = NEW.org_id AND campaign_id = NEW.campaign_id)
         + (SELECT coalesce(sum(reserved_inr), 0) FROM agent_executions
              WHERE org_id = NEW.org_id AND campaign_id = NEW.campaign_id AND status = 'running')
      INTO used;
    IF used + NEW.reserved_inr > cap_campaign THEN
      RAISE EXCEPTION 'campaign budget cap reached' USING ERRCODE = 'TL002';
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER agent_executions_guard_spend BEFORE INSERT ON agent_executions
  FOR EACH ROW EXECUTE FUNCTION guard_spend();

INSERT INTO api_providers (key, category, adapter_class) VALUES
  ('mock', 'llm', 'app.providers.mock'),
  ('anthropic', 'llm', 'app.providers.anthropic');

INSERT INTO workflows (key, version, name, status, temporal_workflow_type) VALUES
  ('campaign', 1, 'Campaign', 'published', 'CampaignWorkflow');

DO $$
DECLARE t text;
BEGIN
  FOREACH t IN ARRAY ARRAY['campaign_plans','content_ideas','content_calendar_items'] LOOP
    EXECUTE format('CREATE TRIGGER set_updated_at BEFORE UPDATE ON %I
      FOR EACH ROW EXECUTE FUNCTION set_updated_at()', t);
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t);
    EXECUTE format('CREATE POLICY tenant_isolation ON %I
      USING (org_id = current_org_id()) WITH CHECK (org_id = current_org_id())', t);
    EXECUTE format('GRANT SELECT, INSERT, UPDATE ON %I TO teamlink_app', t);
  END LOOP;
END $$;
GRANT DELETE ON content_calendar_items TO teamlink_app;
