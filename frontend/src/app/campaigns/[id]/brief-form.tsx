"use client";

import { type FormEvent, useCallback, useEffect, useRef, useState } from "react";

import { Checks, LANGUAGES, str, TextArea, TextField } from "@/components/fields";
import { ErrorText, useFailure } from "@/components/shell";
import { api, ApiError, type Campaign, type Estimate } from "@/lib/api";
import { rupees } from "@/lib/format";
import { m } from "@/lib/messages";

const PLATFORMS = {
  youtube: m.integrations.youtube,
  instagram: m.integrations.instagram,
  facebook: m.integrations.facebook,
};
const DAY_MS = 86_400_000;

function read(element: HTMLFormElement) {
  const form = new FormData(element);
  return {
    name: str(form, "name"),
    offer: str(form, "offer"),
    audience: str(form, "audience"),
    location: str(form, "location"),
    objective: str(form, "objective"),
    languages: form.getAll("languages").map(String),
    platforms: form.getAll("platforms").map(String),
    start_date: str(form, "start_date"),
    duration_days: Number(form.get("duration_days")),
    posts_per_week: Number(form.get("posts_per_week")),
    post_time: str(form, "post_time"),
    budget_inr: Number(form.get("budget_inr")),
  };
}

export function BriefForm({ campaign, onDone }: { campaign: Campaign; onDone: () => void }) {
  const failure = useFailure();
  const element = useRef<HTMLFormElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const [estimate, setEstimate] = useState<Estimate | null>(null);
  const [budget, setBudget] = useState(campaign.spending.campaign_cap_inr);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const t = m.campaigns;
  const brief = campaign.brief;
  const topics = brief.sensitive_topics ?? [];
  const days =
    (Date.parse(campaign.end_date) - Date.parse(campaign.start_date)) / DAY_MS + 1;
  const warn = (field: string) => (brief.missing?.includes(field) ? t.missing : undefined);

  const updateEstimate = useCallback(async () => {
    if (!element.current) return;
    const values = read(element.current);
    setBudget(values.budget_inr);
    try {
      // The estimate depends only on numbers and platforms, so empty text must not stop it.
      const filled = {
        ...values,
        name: values.name || "-",
        offer: values.offer || "-",
        audience: values.audience || "-",
      };
      setEstimate(await api<Estimate>("POST", "/campaigns/estimate", filled));
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) failure(e);
      setEstimate(null); // the form is half filled in; there is nothing to estimate yet
    }
  }, [failure]);

  useEffect(() => {
    // The state is set after the request finishes, not while the effect runs.
     
    void updateEstimate();
    return () => clearTimeout(timer.current);
  }, [updateEstimate]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("POST", `/campaigns/${campaign.id}/plan`, read(event.currentTarget));
      onDone();
    } catch (e) {
      setError(failure(e));
      setBusy(false);
    }
  }

  return (
    <form
      method="post"
      ref={element}
      onSubmit={submit}
      onChange={() => {
        clearTimeout(timer.current);
        timer.current = setTimeout(() => void updateEstimate(), 400);
      }}
    >
      <h2>{t.checkBrief}</h2>
      <p>{t.checkBriefHint}</p>
      {campaign.runs.some((run) => run.is_mock) && <p className="notice">{t.briefMock}</p>}
      <p className="quote">
        <strong>{t.yourBrief}:</strong> {brief.text}
      </p>
      {campaign.risk_tier === "sensitive" && (
        <p className="notice">
          {topics.length > 0
            ? `${t.sensitive} ${topics.map((x) => t.topics[x] ?? x).join(", ")}`
            : t.sensitiveBrand}
        </p>
      )}
      <div className="columns">
        <section className="panel">
          <TextField
            label={t.name}
            name="name"
            defaultValue={campaign.name}
            maxLength={120}
            required
          />
          <TextArea
            label={t.offer}
            warn={warn("offer")}
            name="offer"
            defaultValue={brief.offer}
            maxLength={500}
            required
          />
          <TextArea
            label={t.audience}
            warn={warn("audience")}
            name="audience"
            defaultValue={brief.audience}
            maxLength={500}
            required
          />
          <TextField
            label={t.location}
            warn={warn("location")}
            name="location"
            defaultValue={brief.location}
            maxLength={200}
          />
          <label>
            {t.objective}
            {warn("objective") && <small className="warn">{t.missing}</small>}
            <select name="objective" defaultValue={campaign.objective}>
              {Object.entries(t.objectives).map(([value, text]) => (
                <option key={value} value={value}>
                  {text}
                </option>
              ))}
            </select>
          </label>
        </section>
        <section className="panel">
          <Checks
            label={t.languages}
            warn={warn("languages")}
            name="languages"
            options={LANGUAGES}
            chosen={campaign.languages}
          />
          <Checks
            label={t.platforms}
            warn={warn("platforms")}
            name="platforms"
            options={PLATFORMS}
            chosen={campaign.platforms}
          />
          <TextField
            label={t.startDate}
            name="start_date"
            type="date"
            defaultValue={campaign.start_date}
            required
          />
          <TextField
            label={t.duration}
            warn={warn("duration_days")}
            name="duration_days"
            type="number"
            min={1}
            max={90}
            defaultValue={days}
            required
          />
          <TextField
            label={t.perWeek}
            name="posts_per_week"
            type="number"
            min={1}
            max={7}
            defaultValue={campaign.posts_per_week}
            required
          />
          <TextField
            label={t.postTime}
            name="post_time"
            type="time"
            defaultValue={campaign.post_time.slice(0, 5)}
            required
          />
          <TextField
            label={t.budget}
            name="budget_inr"
            type="number"
            min={1}
            max={campaign.spending.campaign_cap_inr}
            defaultValue={campaign.spending.campaign_cap_inr}
            required
          />
        </section>
      </div>
      {estimate && (
        <section className="panel spaced" aria-live="polite">
          <h2>{t.estimate}</h2>
          <p>
            <strong>
              {estimate.posts} {t.posts}.
            </strong>{" "}
            {t.makingCost} {rupees(estimate.low_inr)}
            {estimate.high_inr !== estimate.low_inr && ` – ${rupees(estimate.high_inr)}`}.
          </p>
          {estimate.posts > estimate.max_posts && (
            <p className="bad">
              {t.tooMany} {estimate.max_posts}.
            </p>
          )}
          {estimate.high_inr > budget && <p className="warn">{t.overBudget}</p>}
        </section>
      )}
      <ErrorText text={error} />
      <button disabled={busy}>{t.confirm}</button>
    </form>
  );
}
