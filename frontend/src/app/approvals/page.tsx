"use client";

import { PostRow } from "@/components/post-row";
import { ErrorText, Shell } from "@/components/shell";
import type { PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.posts;

function Rows({ title, posts }: { title?: string; posts: PostSummary[] }) {
  return (
    <section className="panel spaced">
      {title && <h2>{title}</h2>}
      <ul className="ideas">
        {posts.map((post) => (
          <PostRow key={post.id} post={post} showCampaign />
        ))}
      </ul>
    </section>
  );
}

function Queue() {
  const { data, error } = useLoaded<PostSummary[]>("/posts?todo=true");
  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  if (data.length === 0) return <p>{t.empty}</p>;
  const waiting = data.filter((p) => p.status === "awaiting_approval");
  const groups = [
    { title: t.broken, posts: data.filter((p) => p.error_code && !waiting.includes(p)) },
    { title: t.needsTime, posts: data.filter((p) => p.status === "approved" && !p.error_code) },
  ];
  return (
    <>
      <p>{waiting.length > 0 ? t.intro : t.empty}</p>
      {waiting.length > 0 && <Rows posts={waiting} />}
      {groups
        .filter((g) => g.posts.length > 0)
        .map((g) => (
          <Rows key={g.title} title={g.title} posts={g.posts} />
        ))}
    </>
  );
}

export default function ApprovalsPage() {
  return (
    <Shell>
      <h1>{t.title}</h1>
      <Queue />
    </Shell>
  );
}
