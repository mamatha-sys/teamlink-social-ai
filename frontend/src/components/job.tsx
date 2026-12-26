"use client";

import Link from "next/link";
import { useState } from "react";

import { ErrorText, useCan, useFailure } from "@/components/shell";
import { api, ApiError, type Job } from "@/lib/api";
import { fromField, moment, toField } from "@/lib/format";
import { errorText, m } from "@/lib/messages";

const t = m.publishing;
const CAN_CHANGE = ["scheduled", "paused", "failed"];
export const IN_MOTION = ["scheduled", "uploading", "processing"];

function ChangeForm({ job, onChanged }: { job: Job; onChanged: () => Promise<void> }) {
  const failure = useFailure();
  const [open, setOpen] = useState(false);
  const [taking, setTaking] = useState(false);
  const [firstPost, setFirstPost] = useState(job.error_code === "FIRST_POST");
  const [error, setError] = useState("");
  const problem = job.status !== "scheduled";

  async function run(work: () => Promise<void>) {
    setError("");
    try {
      await work();
      setOpen(false);
      setTaking(false);
      await onChanged();
    } catch (e) {
      if (e instanceof ApiError && e.code === "FIRST_POST") setFirstPost(true);
      setError(failure(e));
    }
  }

  if (taking) {
    return (
      <div className="actions">
        <span>{t.takeSure}</span>
        <button
          className="small danger"
          onClick={() => void run(() => api("DELETE", `/publishing/jobs/${job.id}`))}
        >
          {t.yes}
        </button>
        <button className="quiet small" onClick={() => setTaking(false)}>
          {m.common.cancel}
        </button>
        <ErrorText text={error} />
      </div>
    );
  }
  if (!open) {
    return (
      <div className="actions">
        <button className="quiet small" onClick={() => setOpen(true)}>
          {problem ? t.again : t.move}
        </button>
        <button className="quiet small" onClick={() => setTaking(true)}>
          {t.take}
        </button>
      </div>
    );
  }
  return (
    <form
      method="post"
      onSubmit={(event) => {
        event.preventDefault();
        const form = new FormData(event.currentTarget);
        const at = String(form.get("at") ?? "");
        void run(() =>
          api("PUT", `/publishing/jobs/${job.id}`, {
            at: at ? fromField(at) : null,
            checked: form.get("checked") === "on",
            first_post: form.get("first_post") === "on",
          }),
        );
      }}
    >
      <label>
        {t.when}
        <small>{t.emptyMeansNow}</small>
        <input
          type="datetime-local"
          name="at"
          defaultValue={problem ? "" : toField(job.scheduled_at)}
        />
      </label>
      {job.error_code === "UNSURE" && (
        <label className="check">
          <input type="checkbox" name="checked" required />
          {t.checked}
        </label>
      )}
      {firstPost && (
        <label className="check">
          <input type="checkbox" name="first_post" required />
          {t.firstPost}
        </label>
      )}
      <ErrorText text={error} />
      <div className="actions">
        <button className="small">{t.send}</button>
        <button type="button" className="quiet small" onClick={() => setOpen(false)}>
          {m.common.cancel}
        </button>
      </div>
    </form>
  );
}

/** One post on one platform: where it stands, and what a person can do about it. */
export function JobRow({
  job,
  onChanged,
  showTitle = false,
}: {
  job: Job;
  onChanged: () => Promise<void>;
  showTitle?: boolean;
}) {
  const failure = useFailure();
  const canSchedule = useCan("publish.schedule");
  const [error, setError] = useState("");
  const bad = ["failed", "paused"].includes(job.status);

  async function manualDone() {
    setError("");
    try {
      await api("POST", `/publishing/jobs/${job.id}/manual-done`);
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
  }

  return (
    <li className="idea">
      <div className="idea-when">
        <strong>{moment(job.published_at ?? job.scheduled_at)}</strong>
        <span className="tag">{m.integrations[job.platform]}</span>
        {job.is_mock && <span className="tag-mock">{m.accounts.test}</span>}
      </div>
      <div className="idea-body">
        {showTitle && (
          <h3>
            <Link href={`/posts/${job.post_id}`}>{job.title}</Link>
          </h3>
        )}
        <p className={bad ? "bad" : job.status === "published" ? "good" : undefined}>
          {t.statuses[job.status] ?? job.status}
          <small>{job.account}</small>
        </p>
        {job.error_code && (
          <p className={bad ? "bad" : "warn"}>
            {errorText(job.error_code)}
            {job.error && job.error !== job.error_code && <small>{job.error}</small>}
          </p>
        )}
        {job.status === "published" && job.is_mock && <small>{t.pretend}</small>}
        {job.url && (
          <p>
            <a href={job.url} target="_blank" rel="noreferrer">
              {t.open}
            </a>
          </p>
        )}
        {job.manual_step && (
          <div className="notice">
            <strong>{t.manual}: </strong>
            {t.manualSteps[job.manual_step] ?? job.manual_step}
            {canSchedule && (
              <div className="actions">
                <button className="quiet small" onClick={() => void manualDone()}>
                  {t.manualDone}
                </button>
              </div>
            )}
          </div>
        )}
        <ErrorText text={error} />
        {canSchedule && CAN_CHANGE.includes(job.status) && (
          <ChangeForm key={`${job.status}${job.scheduled_at}`} job={job} onChanged={onChanged} />
        )}
      </div>
    </li>
  );
}
