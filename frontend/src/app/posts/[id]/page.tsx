"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";

import { ErrorText, Shell, useCan, useFailure } from "@/components/shell";
import { api, type Post, type PostContent } from "@/lib/api";
import { day, moment, rupees } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { DecisionPanel, Flags } from "./decision";
import { EditForm } from "./edit-form";

const t = m.posts;
const UNFINISHED = ["idea", "scripting", "qc"];
const isWorking = (p: Post) => UNFINISHED.includes(p.status) && !p.error_code;

function Previews({ post }: { post: Post }) {
  return (
    <>
      <h2>{t.previews}</h2>
      <div className="previews">
        {post.platform_posts.map((p) => (
          <section key={p.platform} className="panel preview">
            <h3>{m.integrations[p.platform] ?? p.platform}</h3>
            <div className="media">{t.noPicture}</div>
            {p.title && (
              <p lang={post.language}>
                <strong>{p.title}</strong>
              </p>
            )}
            <p className="caption" lang={post.language}>
              {p.text}
            </p>
            {p.tags.length > 0 && (
              <small>
                {t.tags}: {p.tags.join(", ")}
              </small>
            )}
            {p.ai_generated && <small>{t.aiLabel}</small>}
          </section>
        ))}
      </div>
    </>
  );
}

function Script({ content, language }: { content: PostContent; language: string }) {
  return (
    <section className="panel spaced">
      <h2>{content.scenes.length > 0 ? t.scenes : t.slides}</h2>
      {content.scenes.map((s, i) => (
        <div key={i} className="part">
          <h3>
            {t.scene} {i + 1} · {s.seconds} {t.seconds}
          </h3>
          <p>
            <small>{t.voice}</small>
            <span lang={language}>{s.voiceover}</span>
          </p>
          <p>
            <small>{t.onScreen}</small>
            <span lang={language}>{s.on_screen_text}</span>
          </p>
          <p>
            <small>{t.visual}</small>
            {s.visual}
          </p>
        </div>
      ))}
      {content.slides.map((s, i) => (
        <div key={i} className="part">
          <h3 lang={language}>
            {content.slides.length > 1 && `${i + 1}. `}
            {s.heading}
          </h3>
          <p lang={language}>{s.text}</p>
          <small>
            {t.visual}: {s.visual}
          </small>
        </div>
      ))}
    </section>
  );
}

function Checks({ post }: { post: Post }) {
  const { report } = post;
  if (!report) return null;
  const enough = report.score >= report.pass_score;
  const verdict = report.passed ? t.passed : enough ? t.redPoints : t.notPassed;
  const proved = (post.content?.claims ?? []).filter(
    (c) => c.source_quote && !post.flags.some((f) => f.kind === "claim" && f.quote === c.quote),
  );
  return (
    <section className="panel spaced">
      <h2>
        {t.checks}: {report.score}/100
      </h2>
      {report.is_mock && <p className="notice">{t.mockReport}</p>}
      <p className={report.passed ? "good" : "bad"}>{verdict}</p>
      <ul className="rows">
        {Object.entries(t.scoreParts).map(([key, label]) => (
          <li key={key}>
            <span>{label}</span>
            <span>
              {report.scores[key]}/{t.scoreMax[key]}
            </span>
          </li>
        ))}
      </ul>
      {report.problems.map((p, i) => (
        <div key={i} className="part">
          <strong>{p.where}</strong>: {p.what}
          <small>{p.fix}</small>
        </div>
      ))}
      {proved.length > 0 && (
        <>
          <h3>{t.proved}</h3>
          <ul>
            {proved.map((c) => (
              <li key={c.quote}>
                <span lang={post.language}>{c.quote}</span>
                <small>
                  {t.proof} “{c.source_quote}”
                </small>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

function History({ post }: { post: Post }) {
  return (
    <section className="panel spaced">
      <h2>{t.history}</h2>
      <ul className="rows">
        {post.decisions.map((d) => (
          <li key={d.at}>
            <span>
              {t.decisions[d.decision] ?? d.decision}
              {d.comments && <small>“{d.comments}”</small>}
            </span>
            <span>
              {d.by}, {moment(d.at)}
            </span>
          </li>
        ))}
        {post.versions.map((v) => (
          <li key={v.version}>
            <span>
              {t.version} {v.version}
              {v.score !== null && ` · ${v.score}/100`}
              {v.is_mock && <span className="tag-mock"> {m.home.mock}</span>}
            </span>
            <span>
              {v.author}, {moment(v.created_at)}
            </span>
          </li>
        ))}
        <li>
          <span>{t.cost}</span>
          <span>{rupees(post.cost_inr)}</span>
        </li>
      </ul>
    </section>
  );
}

function PostView({ id }: { id: string }) {
  const failure = useFailure();
  const canApprove = useCan("content.approve");
  const canEdit = useCan("content.edit");
  const { data: post, error, reload } = useLoaded<Post>(`/posts/${id}`, isWorking);
  const [editing, setEditing] = useState(false);
  const [actionError, setActionError] = useState("");

  async function retry() {
    setActionError("");
    try {
      await api("POST", `/posts/${id}/retry`);
    } catch (e) {
      setActionError(failure(e));
    }
    await reload();
  }

  if (!post) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  const waiting = post.status === "awaiting_approval";
  const { content } = post;
  return (
    <>
      <p>
        <Link href="/approvals">{t.back}</Link>
      </p>
      <h1 lang={post.language}>{post.title}</h1>
      <p className="who">
        <Link href={`/campaigns/${post.campaign_id}`}>{post.campaign}</Link> · {post.brand} ·{" "}
        {day(post.planned_date)}, {post.post_time.slice(0, 5)} · {m.campaigns.formats[post.format]} ·{" "}
        {post.risk_tier === "sensitive" && `${t.sensitive} · `}
        <strong>{t.statuses[post.status] ?? post.status}</strong>
      </p>
      <ErrorText text={error || actionError} />
      {post.error_code && (
        <section className="panel spaced">
          <ErrorText text={errorText(post.error_code)} />
          {canEdit && <button onClick={() => void retry()}>{t.retry}</button>}
        </section>
      )}
      {isWorking(post) && (
        <p className="panel" aria-live="polite">
          <strong>{t.writing}</strong>
        </p>
      )}
      {post.is_mock && <p className="notice">{t.mockText}</p>}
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
        <>
          {post.platform_posts.length > 0 && <Previews post={post} />}
          {content && <Script content={content} language={post.language} />}
          <Checks post={post} />
          {post.flags.length > 0 && (
            <Flags post={post} canConfirm={waiting && canApprove} onChanged={reload} />
          )}
          {waiting && canApprove && <DecisionPanel post={post} onChanged={reload} />}
          {canEdit && content && (waiting || post.status === "approved") && (
            <p>
              <button className="quiet" onClick={() => setEditing(true)}>
                {t.edit}
              </button>
            </p>
          )}
          <History post={post} />
        </>
      )}
    </>
  );
}

export default function PostPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <Shell>
      <PostView id={id} />
    </Shell>
  );
}
