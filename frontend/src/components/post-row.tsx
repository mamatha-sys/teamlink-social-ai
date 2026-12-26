import Link from "next/link";

import type { PostSummary } from "@/lib/api";
import { day } from "@/lib/format";
import { errorText, m } from "@/lib/messages";

const t = m.posts;

/** One post in a list, with its state and a link to read it. */
export function PostRow({ post, showCampaign = false }: { post: PostSummary; showCampaign?: boolean }) {
  return (
    <li className="idea">
      <div className="idea-when">
        <strong>{day(post.planned_date)}</strong>
        <span className="tag">{m.campaigns.formats[post.format]}</span>
        {post.risk_tier === "sensitive" && <span className="tag bad">{t.sensitive}</span>}
      </div>
      <div className="idea-body">
        <h3 lang={post.language}>
          <Link href={`/posts/${post.id}`}>{post.title}</Link>
        </h3>
        <small>
          {showCampaign && `${post.brand} · ${post.campaign} · `}
          {post.platforms.map((p) => m.integrations[p] ?? p).join(", ")}
          {post.score !== null && ` · ${post.score}/100`}
        </small>
        {post.error_code ? (
          <p className="bad">
            {t.stopped}: {errorText(post.error_code)}
          </p>
        ) : (
          <p className={post.status === "approved" ? "good" : undefined}>
            {t.statuses[post.status] ?? post.status}
          </p>
        )}
      </div>
    </li>
  );
}
