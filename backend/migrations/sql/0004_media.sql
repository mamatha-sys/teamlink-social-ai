-- Milestones 3 and 4: pictures, voice and video, and the approval of the finished post.

ALTER TABLE brands ADD COLUMN logo_asset_id uuid;
ALTER TABLE brands ADD FOREIGN KEY (org_id, logo_asset_id) REFERENCES media_assets (org_id, id);

ALTER TABLE media_assets
  ADD COLUMN is_mock boolean NOT NULL DEFAULT false,
  -- Where it came from: the prompt, or the stock site, its page and who made it.
  ADD COLUMN origin jsonb NOT NULL DEFAULT '{}';

ALTER TABLE content_items
  -- Goes up when a person asks for new pictures, so the old ones are not used again.
  ADD COLUMN media_run int NOT NULL DEFAULT 1,
  -- What the checks measured on the finished files.
  ADD COLUMN media_report jsonb;

-- Every file that is sent, in order. A carousel has several.
ALTER TABLE content_variants ADD COLUMN media_asset_ids uuid[] NOT NULL DEFAULT '{}';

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
  IF EXISTS (SELECT 1 FROM unnest(NEW.media_asset_ids) a(id) WHERE NOT EXISTS (
       SELECT 1 FROM media_assets m WHERE m.id = a.id AND m.org_id = NEW.org_id
         AND m.content_item_id = NEW.content_item_id)) THEN
    RAISE EXCEPTION 'a media file does not belong to this post';
  END IF;

  -- The script and every file are part of the content: a change needs a new approval.
  NEW.content_hash := encode(sha256(convert_to(jsonb_build_array(
    NEW.content_item_id, NEW.social_account_id, NEW.platform, NEW.title, NEW.caption,
    NEW.description, NEW.tags, NEW.aspect_ratio, NEW.primary_asset_id, NEW.cover_asset_id,
    NEW.platform_options, NEW.script_id, NEW.media_asset_ids)::text, 'UTF8')), 'hex');

  IF TG_OP = 'UPDATE' AND NEW.content_hash <> OLD.content_hash AND EXISTS (
       SELECT 1 FROM publishing_jobs
       WHERE content_variant_id = OLD.id AND status IN ('uploading','processing','published')) THEN
    RAISE EXCEPTION 'content is being published or already published and cannot be edited';
  END IF;
  RETURN NEW;
END $$;

-- A finished post has its files. Without them there is nothing a person could have seen.
CREATE FUNCTION guard_approval_media() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.covers = 'post' AND NEW.decision = 'approved' AND OLD.decision <> 'approved'
     AND NOT EXISTS (SELECT 1 FROM content_variants WHERE org_id = NEW.org_id
       AND id = NEW.content_variant_id AND cardinality(media_asset_ids) > 0) THEN
    RAISE EXCEPTION 'approval refused: the finished post has no picture or video';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER approval_requests_guard_media BEFORE UPDATE ON approval_requests
  FOR EACH ROW EXECUTE FUNCTION guard_approval_media();

-- Until now only words could be approved. Those posts are waiting for their picture or video.
UPDATE content_items SET status = 'producing' WHERE status = 'approved';

INSERT INTO api_providers (key, category, adapter_class) VALUES
  ('bfl', 'image', 'app.providers.bfl'),
  ('sarvam', 'tts', 'app.providers.sarvam'),
  ('pexels', 'video', 'app.providers.pexels');

-- After a restart the worker wakes the campaigns that still have work. It cannot know the
-- tenant before it asks, so this one question is answered with the rights of the owner.
CREATE FUNCTION campaigns_with_open_work() RETURNS TABLE (org_id uuid, campaign_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT DISTINCT i.org_id, i.campaign_id FROM content_items i
    JOIN campaigns c ON c.id = i.campaign_id
    WHERE c.status = 'active' AND i.error_code IS NULL AND i.deleted_at IS NULL
      AND i.status IN ('idea','scripting','qc','producing')
$$;
REVOKE ALL ON FUNCTION campaigns_with_open_work() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION campaigns_with_open_work() TO teamlink_app;
