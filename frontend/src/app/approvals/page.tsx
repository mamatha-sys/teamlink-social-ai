"use client";

import { PostRow } from "@/components/post-row";
import { ErrorText, Shell } from "@/components/shell";
import type { PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.posts;

function Queue() {
  const { data, error } = useLoaded<PostSummary[]>("/posts?waiting=true");
  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  if (data.length === 0) return <p>{t.empty}</p>;
  return (
    <>
      <p>{t.intro}</p>
      <section className="panel">
        <ul className="ideas">
          {data.map((post) => (
            <PostRow key={post.id} post={post} showCampaign />
          ))}
        </ul>
      </section>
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
