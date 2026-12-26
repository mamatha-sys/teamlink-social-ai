import Link from "next/link";

import { Icon, type IconName } from "@/components/icons";
import { Pill, Platforms } from "@/components/ui";
import type { PostSummary } from "@/lib/api";
import { day, mediaUrl, moment } from "@/lib/format";
import { errorText, m, postStatus, postTone } from "@/lib/messages";

const t = m.posts;
const KIND: Record<string, IconName> = { short_video: "play", image: "content", carousel: "content" };

/** The picture of a post, or a plain card until there is one. */
export function Thumb({ post, tiny = false }: { post: PostSummary; tiny?: boolean }) {
  const kind = KIND[post.format] ?? "content";
  return (
    <span className={tiny ? "thumb tiny" : "thumb"}>
      {post.thumb_id ? (
        // The file is private, and the browser keeps it.
        // eslint-disable-next-line @next/next/no-img-element
        <img src={mediaUrl(post.thumb_id)} alt="" loading="lazy" />
      ) : (
        <Icon name={kind} size={tiny ? 24 : 34} />
      )}
    </span>
  );
}

export function PostPill({ post }: { post: PostSummary }) {
  return (
    <Pill tone={postTone(post)}>{post.error_code ? t.stopped : postStatus(post)}</Pill>
  );
}

const when = (post: PostSummary) =>
  post.goes_out_at ? moment(post.goes_out_at) : day(post.planned_date);

/** One post in a list, with its state and the next thing to do. */
export function PostRow({
  post,
  showCampaign = false,
  action,
}: {
  post: PostSummary;
  showCampaign?: boolean;
  action?: string;
}) {
  return (
    <li className="post-row">
      <Thumb post={post} tiny />
      <div>
        <h3 lang={post.language}>
          <Link href={`/posts/${post.id}`}>{post.title}</Link>
        </h3>
        <div className="meta">
          <PostPill post={post} />
          <span>{when(post)}</span>
          <span>{m.campaigns.formats[post.format]}</span>
          <Platforms names={post.platforms} />
          {post.risk_tier === "sensitive" && <span className="bad">{t.sensitive}</span>}
        </div>
        {showCampaign && <small>{`${post.brand} · ${post.campaign}`}</small>}
        {post.error_code && <small className="bad">{errorText(post.error_code)}</small>}
      </div>
      {action && (
        <Link className="button quiet small" href={`/posts/${post.id}`}>
          {action}
        </Link>
      )}
    </li>
  );
}

export function PostCard({ post }: { post: PostSummary }) {
  return (
    <Link className="card" href={`/posts/${post.id}`}>
      <Thumb post={post} />
      <span className="card-body">
        <PostPill post={post} />
        <h3 lang={post.language}>{post.title}</h3>
        <span className="who">{`${m.campaigns.formats[post.format]} · ${when(post)}`}</span>
        <Platforms names={post.platforms} />
      </span>
    </Link>
  );
}
