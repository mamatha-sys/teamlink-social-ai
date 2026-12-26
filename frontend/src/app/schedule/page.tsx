"use client";

import Link from "next/link";
import { useState } from "react";

import { IN_MOTION, JobRow } from "@/components/job";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { Empty, PageHead } from "@/components/ui";
import { api, type Controls, type Job } from "@/lib/api";
import { moment } from "@/lib/format";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.publishing;

function KillSwitch() {
  const failure = useFailure();
  const canPause = useCan("publish.pause");
  const { data, error, reload } = useLoaded<Controls>("/publishing/controls");
  const [sure, setSure] = useState(false);
  const [problem, setProblem] = useState("");
  if (!data) return <ErrorText text={error} />;

  async function set(paused: boolean) {
    setProblem("");
    setSure(false);
    try {
      await api("PUT", "/publishing/controls", { paused });
    } catch (e) {
      setProblem(failure(e));
    }
    await reload();
  }

  return (
    <>
      <ErrorText text={problem} />
      {data.stopped_for_everyone && <p className="notice">{t.stoppedForEveryone}</p>}
      {data.paused ? (
        <section className="panel spaced">
          <p className="bad">
            {t.stopped}
            {data.paused_by && data.paused_at && (
              <small>
                {t.stoppedBy} {data.paused_by}, {moment(data.paused_at)}
              </small>
            )}
          </p>
          {canPause && (
            <>
              <button onClick={() => void set(false)}>{t.start}</button>
              <small>{t.startHint}</small>
            </>
          )}
        </section>
      ) : (
        canPause &&
        (sure ? (
          <div className="actions spaced">
            <span>{t.stopSure}</span>
            <button className="danger" onClick={() => void set(true)}>
              {t.stopYes}
            </button>
            <button className="quiet" onClick={() => setSure(false)}>
              {m.common.cancel}
            </button>
          </div>
        ) : (
          <p>
            <button className="danger" onClick={() => setSure(true)}>
              {t.stop}
            </button>
          </p>
        ))
      )}
    </>
  );
}

function Jobs() {
  const { data, error, reload } = useLoaded<Job[]>("/publishing/jobs", (jobs) =>
    jobs.some((j) => IN_MOTION.includes(j.status)),
  );
  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  if (data.length === 0) {
    return (
      <Empty icon="schedule" title={t.empty} text={t.emptyText}>
        <Link className="button" href="/approvals">
          {t.choose}
        </Link>
      </Empty>
    );
  }
  const groups = [
    {
      title: t.problems,
      jobs: data.filter(
        (j) => j.manual_step || (j.status !== "published" && !IN_MOTION.includes(j.status)),
      ),
    },
    { title: t.coming, jobs: data.filter((j) => IN_MOTION.includes(j.status)) },
    {
      title: t.done,
      jobs: data.filter((j) => j.status === "published" && !j.manual_step).reverse(),
    },
  ];
  return (
    <>
      <ErrorText text={error} />
      {groups
        .filter((g) => g.jobs.length > 0)
        .map((g) => (
          <section key={g.title} className="panel spaced">
            <h2>{g.title}</h2>
            <ul className="ideas">
              {g.jobs.map((job) => (
                <JobRow key={job.id} job={job} onChanged={reload} showTitle />
              ))}
            </ul>
          </section>
        ))}
    </>
  );
}

export default function SchedulePage() {
  return (
    <>
      <PageHead title={t.title} text={t.intro} />
      <KillSwitch />
      <Jobs />
    </>
  );
}
