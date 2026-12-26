"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useState } from "react";

import { Icon } from "@/components/icons";
import { PostPill } from "@/components/post-row";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { PageHead, Steps, Tabs } from "@/components/ui";
import { api, type Post } from "@/lib/api";
import { day } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { Checks, History, MediaChecks } from "./checks";
import { DecisionPanel, Flags, NewMediaButton } from "./decision";
import { EditForm } from "./edit-form";
import { Preview, Script } from "./preview";
import { SchedulePanel } from "./schedule";

const t = m.posts;
const UNFINISHED = ["idea", "scripting", "qc", "producing"];
const CAN_EDIT = ["producing", "approved", "scheduled"];
const isWorking = (p: Post) => UNFINISHED.includes(p.status) && !p.error_code;

function stage(post: Post): number {
  if (post.status === "producing") return 1;
  if (post.status === "awaiting_approval") return post.waiting_for === "post" ? 2 : 0;
  return { approved: 3, scheduled: 4, published: 5 }[post.status] ?? 0;
}

function Problem({ post, onChanged }: { post: Post; onChanged: () => Promise<void> }) {
  const failure = useFailure();
  const canEdit = useCan("content.edit");
  const [error, setError] = useState("");
  if (!post.error_code) return null;

  async function retry() {
    setError("");
    try {
      await api("POST", `/posts/${post.id}/retry`);
    } catch (e) {
      setError(failure(e));
    }
    await onChanged();
  }

  return (
    <section className="panel spaced">
      <ErrorText text={errorText(post.error_code)} />
      <MediaChecks post={post} />
      <ErrorText text={error} />
      {canEdit && (
        <div className="actions">
          {post.error_code !== "MEDIA_CHECKS" && (
            <button onClick={() => void retry()}>{t.retry}</button>
          )}
          {post.status === "producing" && <NewMediaButton post={post} onChanged={onChanged} />}
        </div>
      )}
    </section>
  );
}

/** Everything a person can do with the post now, beside the post itself. */
function Side({
  post,
  onChanged,
  onEdit,
}: {
  post: Post;
  onChanged: () => Promise<void>;
  onEdit: () => void;
}) {
  const canApprove = useCan("content.approve");
  const canEdit = useCan("content.edit");
  const waiting = post.status === "awaiting_approval";
  const timed = ["approved", "scheduled", "published"].includes(post.status);
  return (
    <>
      <Problem post={post} onChanged={onChanged} />
      {isWorking(post) && (
        <section className="panel spaced" aria-live="polite">
          <strong>{post.status === "producing" ? t.making : t.writing}</strong>
        </section>
      )}
      {post.flags.length > 0 && (
        <Flags post={post} canConfirm={waiting && canApprove} onChanged={onChanged} />
      )}
      {waiting && canApprove && <DecisionPanel post={post} onChanged={onChanged} />}
      {timed && <SchedulePanel post={post} onChanged={onChanged} />}
      {canEdit && post.content && (waiting || CAN_EDIT.includes(post.status)) && (
        <button className="quiet" onClick={onEdit}>
          <Icon name="text" size={18} />
          {t.edit}
        </button>
      )}
    </>
  );
}

function PostView({ id }: { id: string }) {
  const justDone = useSearchParams().get("after");
  const { data: post, error, reload } = useLoaded<Post>(`/posts/${id}`, isWorking);
  const [editing, setEditing] = useState(false);
  const [tab, setTab] = useState<"preview" | "checks" | "history">("preview");

  if (!post) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  const { content, report } = post;
  return (
    <>
      <PageHead
        title={post.title}
        lang={post.language}
        back={{ href: "/posts", label: t.back }}
        text={
          <span className="actions">
            <PostPill post={post} />
            <span>
              <Link href={`/campaigns/${post.campaign_id}`}>{post.campaign}</Link> · {post.brand} ·{" "}
              {day(post.planned_date)}, {post.post_time.slice(0, 5)} ·{" "}
              {m.campaigns.formats[post.format]}
            </span>
            {post.risk_tier === "sensitive" && <span className="bad">{t.sensitive}</span>}
          </span>
        }
      />
      {justDone && t.after[justDone] && <p className="notice good">{t.after[justDone]}</p>}
      {post.status !== "rejected" && <Steps names={t.stages} at={stage(post)} />}
      <ErrorText text={error} />
      {editing && content ? (
        <EditForm
          post={post}
          content={content}
          onDone={() => {
            setEditing(false);
            void reload();
          }}
          onCancel={() => setEditing(false)}
        />
      ) : (
        <div className="wide-left">
          <div>
            <Tabs
              label={post.title}
              current={tab}
              onChange={setTab}
              tabs={[
                { key: "preview" as const, label: t.tabs.preview },
                { key: "checks" as const, label: t.tabs.checks, count: report?.score },
                { key: "history" as const, label: t.tabs.history },
              ]}
            />
            {post.is_mock && <p className="notice">{t.mockText}</p>}
            {tab === "preview" && (
              <>
                <Preview post={post} />
                {content && <Script content={content} language={post.language} />}
              </>
            )}
            {tab === "checks" && <Checks post={post} />}
            {tab === "history" && <History post={post} />}
          </div>
          <div className="stick">
            <Side post={post} onChanged={reload} onEdit={() => setEditing(true)} />
          </div>
        </div>
      )}
    </>
  );
}

export default function PostPage() {
  const { id } = useParams<{ id: string }>();
  return <PostView key={id} id={id} />;
}
