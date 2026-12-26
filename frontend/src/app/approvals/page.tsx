"use client";

import { PostRow } from "@/components/post-row";
import { ErrorText } from "@/components/shell";
import { Empty, PageHead } from "@/components/ui";
import type { PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.posts;

function Rows({
  title,
  posts,
  action,
}: {
  title?: string;
  posts: PostSummary[];
  action: string;
}) {
  return (
    <section className="panel spaced">
      {title && <h2>{title}</h2>}
      <ul className="plain">
        {posts.map((post) => (
          <PostRow key={post.id} post={post} action={action} showCampaign />
        ))}
      </ul>
    </section>
  );
}

function Queue() {
  const { data, error } = useLoaded<PostSummary[]>("/posts?todo=true");
  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  if (data.length === 0) return <Empty icon="approve" title={t.empty} text={t.emptyText} />;
  const waiting = data.filter((p) => p.status === "awaiting_approval");
  const groups = [
    { title: t.broken, action: t.look, posts: data.filter((p) => p.error_code && !waiting.includes(p)) },
    {
      title: t.needsTime,
      action: t.chooseTime,
      posts: data.filter((p) => p.status === "approved" && !p.error_code),
    },
  ];
  return (
    <>
      {waiting.length > 0 ? <Rows posts={waiting} action={t.open} /> : <p>{t.empty}.</p>}
      {groups
        .filter((g) => g.posts.length > 0)
        .map((g) => (
          <Rows key={g.title} {...g} />
        ))}
    </>
  );
}

export default function ApprovalsPage() {
  return (
    <>
      <PageHead title={t.title} text={t.intro} />
      <Queue />
    </>
  );
}
