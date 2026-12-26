"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";

import { str, TextArea } from "@/components/fields";
import { ErrorText, useFailure } from "@/components/shell";
import { api, type Flag, type Post, type PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";

const t = m.posts;

export function Flags({
  post,
  canConfirm,
  onChanged,
}: {
  post: Post;
  canConfirm: boolean;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const [error, setError] = useState("");

  async function confirm(flag: Flag, confirmed: boolean) {
    setError("");
    try {
      await api("PUT", `/posts/${post.id}/flags/${flag.id}`, { confirmed });
    } catch (e) {
      setError(failure(e));
    }
    await onChanged();
  }

  return (
    <section className="panel spaced">
      <h2>{post.open_flags > 0 ? t.flags : t.flagsDone}</h2>
      <ErrorText text={error} />
      {post.flags.map((flag) => (
        <div key={flag.id} className={flag.confirmed_by ? "flag ok" : "flag"}>
          <blockquote lang={post.language}>{flag.quote}</blockquote>
          <p>
            {t.flagKinds[flag.kind]} ({t.flagReasons[flag.reason] ?? flag.reason})
          </p>
          <div className="actions">
            {flag.confirmed_by && (
              <span className="good">
                {t.confirmedBy} {flag.confirmed_by}
              </span>
            )}
            {canConfirm && (
              <button
                className="quiet small"
                onClick={() => void confirm(flag, !flag.confirmed_by)}
              >
                {flag.confirmed_by ? t.undo : t.confirm}
              </button>
            )}
          </div>
        </div>
      ))}
    </section>
  );
}

/** Keeps the words and pays for new pictures or a new recording. */
export function NewMediaButton({
  post,
  onChanged,
}: {
  post: Post;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const [sure, setSure] = useState(false);
  const [error, setError] = useState("");

  async function send() {
    setSure(false);
    setError("");
    try {
      await api("POST", `/posts/${post.id}/new-media`, { seen: post.seen });
    } catch (e) {
      setError(failure(e));
    }
    await onChanged();
  }

  if (!sure) {
    return (
      <>
        <button className="quiet" onClick={() => setSure(true)}>
          {t.newMedia}
        </button>
        <ErrorText text={error} />
      </>
    );
  }
  return (
    <>
      <span>{t.newMediaSure}</span>
      <button onClick={() => void send()}>{t.newMediaYes}</button>
      <button className="quiet" onClick={() => setSure(false)}>
        {m.common.cancel}
      </button>
    </>
  );
}

export function DecisionPanel({ post, onChanged }: { post: Post; onChanged: () => Promise<void> }) {
  const failure = useFailure();
  const router = useRouter();
  const [asking, setAsking] = useState<"changes" | "reject" | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const blocked = post.open_flags > 0 || post.needs_second_person;
  const finished = post.waiting_for === "post";

  async function send(action: string, body: object = {}) {
    setBusy(true);
    setError("");
    try {
      await api("POST", `/posts/${post.id}/${action}`, { seen: post.seen, ...body });
      // The next post is waiting in the list. A finished post still needs a time, on this page.
      if (action === "reject" || (action === "approve" && !finished)) {
        const todo = await api<PostSummary[]>("GET", "/posts?todo=true");
        const next = todo.find((p) => p.status === "awaiting_approval" && p.id !== post.id);
        return router.push(next ? `/posts/${next.id}?after=${action}` : "/approvals");
      }
      setAsking(null);
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }

  return (
    <section className="panel spaced">
      <p>{finished ? t.wholePost : t.wordsOnly}</p>
      <ErrorText text={error} />
      {asking === "changes" && (
        <form
          method="post"
          onSubmit={(event) => {
            event.preventDefault();
            const form = new FormData(event.currentTarget);
            void send("request-changes", { comments: str(form, "comments") });
          }}
        >
          <TextArea label={t.changesLabel} name="comments" minLength={3} maxLength={2000} required />
          <div className="actions">
            <button disabled={busy}>{t.changesSend}</button>
            <button type="button" className="quiet" onClick={() => setAsking(null)}>
              {m.common.cancel}
            </button>
          </div>
        </form>
      )}
      {asking === "reject" && (
        <div className="actions">
          <span>{t.rejectSure}</span>
          <button className="danger" disabled={busy} onClick={() => void send("reject")}>
            {t.rejectYes}
          </button>
          <button className="quiet" onClick={() => setAsking(null)}>
            {t.keep}
          </button>
        </div>
      )}
      {asking === null && (
        <>
          {post.needs_second_person && <p className="bad">{t.secondPerson}</p>}
          {post.open_flags > 0 && <p className="bad">{t.confirmFirst}</p>}
          <div className="stack">
            <button disabled={busy || blocked} onClick={() => void send("approve")}>
              {finished ? t.approvePost : t.approve}
            </button>
            {finished && <NewMediaButton post={post} onChanged={onChanged} />}
            <button className="quiet" disabled={busy} onClick={() => setAsking("changes")}>
              {finished ? t.changeWords : t.changes}
            </button>
            <button className="quiet" disabled={busy} onClick={() => setAsking("reject")}>
              {t.reject}
            </button>
          </div>
        </>
      )}
    </section>
  );
}
