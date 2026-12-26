"use client";

import { useEffect } from "react";

import { PostRow } from "@/components/post-row";
import { ErrorText, useCan } from "@/components/shell";
import type { Campaign, PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.posts;
const isWorking = (p: PostSummary) =>
  ["idea", "scripting", "qc", "producing"].includes(p.status) && !p.error_code;

/** The posts of an approved plan, while they are written and after. */
export function PostsView({
  campaign,
  onRetry,
  onChanged,
}: {
  campaign: Campaign;
  onRetry: () => Promise<void>;
  onChanged: () => Promise<void>;
}) {
  const canCreate = useCan("campaign.create");
  const { data, error, reload } = useLoaded<PostSummary[]>(
    `/posts?campaign_id=${campaign.id}`,
    (posts) => posts.some(isWorking),
  );
  const working = data?.some(isWorking) ?? false;
  const finished = data?.filter((p) => !isWorking(p)).length ?? 0;
  // The spending and the work list on the page belong to the same progress.
  useEffect(() => {
    if (finished > 0) void onChanged();
  }, [finished, onChanged]);

  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  const stopped = data.some((p) => p.error_code);
  const decided = data.every((p) => ["approved", "rejected", "scheduled", "published"].includes(p.status));

  async function retry() {
    await onRetry();
    await reload();
  }

  return (
    <section className="panel spaced">
      <h2>{t.inCampaign}</h2>
      <ErrorText text={error} />
      {working && (
        <p aria-live="polite">
          <strong>{t.working}</strong>
        </p>
      )}
      {decided && <p className="notice good">{t.allDone}</p>}
      {canCreate && (working || stopped) && (
        <button className="quiet small" onClick={() => void retry()}>
          {stopped ? t.retryAll : t.wake}
        </button>
      )}
      <ul className="ideas">
        {data.map((post) => (
          <PostRow key={post.id} post={post} />
        ))}
      </ul>
    </section>
  );
}
