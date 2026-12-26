"use client";

import { type FormEvent, useState } from "react";

import { str, TextArea, TextField } from "@/components/fields";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { api, type Campaign, type Idea, type Plan } from "@/lib/api";
import { day, rupees } from "@/lib/format";
import { m } from "@/lib/messages";

const t = m.campaigns;

function IdeaCard({
  idea,
  campaign,
  editable,
  onChanged,
}: {
  idea: Idea;
  campaign: Campaign;
  editable: boolean;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const [editing, setEditing] = useState(false);
  const [error, setError] = useState("");

  async function save(change: Partial<Idea>) {
    const { topic, angle, planned_date, skipped } = { ...idea, ...change };
    setError("");
    try {
      await api("PUT", `/campaigns/${campaign.id}/ideas/${idea.id}`, {
        topic,
        angle,
        planned_date,
        skipped,
      });
      await onChanged();
      setEditing(false);
    } catch (e) {
      setError(failure(e));
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void save({
      topic: str(form, "topic"),
      angle: str(form, "angle"),
      planned_date: str(form, "planned_date"),
    });
  }

  return (
    <li className={`idea ${idea.skipped ? "skipped" : ""}`}>
      <div className="idea-when">
        <strong>{day(idea.planned_date)}</strong>
        <span>{idea.post_time.slice(0, 5)}</span>
        <span className="tag">{t.formats[idea.format]}</span>
        <span className="tag">{idea.language === "te" ? m.common.te : m.common.en}</span>
        {idea.skipped && <span className="tag">{t.skipped}</span>}
      </div>
      {editing ? (
        <form method="post" onSubmit={submit}>
          <TextField label={t.topic} name="topic" defaultValue={idea.topic} maxLength={150} required />
          <TextArea label={t.angle} name="angle" defaultValue={idea.angle} maxLength={600} required />
          <TextField
            label={t.date}
            name="planned_date"
            type="date"
            min={campaign.start_date}
            max={campaign.end_date}
            defaultValue={idea.planned_date}
            required
          />
          <ErrorText text={error} />
          <div className="actions">
            <button>{m.common.save}</button>
            <button type="button" className="quiet" onClick={() => setEditing(false)}>
              {m.common.cancel}
            </button>
          </div>
        </form>
      ) : (
        <div className="idea-body">
          <h3 lang={idea.language}>{idea.topic}</h3>
          <p lang={idea.language}>{idea.angle}</p>
          <small>
            {idea.pillar} · {idea.platforms.map((p) => m.integrations[p] ?? p).join(", ")}
          </small>
          <ErrorText text={error} />
          {editable && (
            <div className="actions">
              <button className="quiet small" onClick={() => setEditing(true)}>
                {t.edit}
              </button>
              <button className="quiet small" onClick={() => void save({ skipped: !idea.skipped })}>
                {idea.skipped ? t.unskip : t.skip}
              </button>
            </div>
          )}
        </div>
      )}
    </li>
  );
}

function Decision({ campaign, onChanged }: { campaign: Campaign; onChanged: () => Promise<void> }) {
  const failure = useFailure();
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function send(action: string, body?: unknown) {
    setBusy(true);
    setError("");
    try {
      await api("POST", `/campaigns/${campaign.id}/plan/${action}`, body);
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }

  return (
    <section className="panel spaced">
      <ErrorText text={error} />
      {asking ? (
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
            <button type="button" className="quiet" onClick={() => setAsking(false)}>
              {m.common.cancel}
            </button>
          </div>
        </form>
      ) : (
        <>
          <p>{t.approveHint}</p>
          <div className="actions">
            <button disabled={busy} onClick={() => void send("approve")}>
              {t.approve}
            </button>
            <button className="quiet" disabled={busy} onClick={() => setAsking(true)}>
              {t.changes}
            </button>
          </div>
        </>
      )}
    </section>
  );
}

export function PlanView({
  campaign,
  plan,
  onChanged,
}: {
  campaign: Campaign;
  plan: Plan;
  onChanged: () => Promise<void>;
}) {
  const waiting = campaign.status === "plan_review";
  const canApprove = useCan("content.approve");
  const canEdit = useCan("content.edit");
  const { strategy } = plan;
  return (
    <>
      {plan.is_mock && <p className="notice">{t.planMock}</p>}
      {waiting && canApprove && <Decision campaign={campaign} onChanged={onChanged} />}
      <div className="wide-left">
        <section className="panel">
          <h2>{t.calendar}</h2>
          <p>
            {plan.ideas.filter((i) => !i.skipped).length} {t.posts}. {t.planEstimate}{" "}
            {rupees(plan.estimate_inr)}.
          </p>
          <ul className="ideas">
            {plan.ideas.map((idea) => (
              <IdeaCard
                key={idea.id}
                idea={idea}
                campaign={campaign}
                editable={waiting && canEdit}
                onChanged={onChanged}
              />
            ))}
          </ul>
        </section>
        <section className="panel">
          <h2>{t.strategy}</h2>
          <p>{strategy.summary}</p>
          <h3>{t.persona}</h3>
          <p>{strategy.persona}</p>
          <h3>{t.pillars}</h3>
          <ul>
            {strategy.pillars.map((p) => (
              <li key={p.name}>
                <strong>{p.name}:</strong> {p.purpose}
              </li>
            ))}
          </ul>
          <h3>{t.keyMessages}</h3>
          <ul>
            {strategy.key_messages.map((text) => (
              <li key={text}>{text}</li>
            ))}
          </ul>
        </section>
      </div>
    </>
  );
}
