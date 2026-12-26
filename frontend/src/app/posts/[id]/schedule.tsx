"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { IN_MOTION, JobRow } from "@/components/job";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { api, type Job, type Post } from "@/lib/api";
import { fromField } from "@/lib/format";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.publishing;

/** The planned time, unless it has passed. An empty field means as soon as possible. */
function planned(post: Post): string {
  const value = `${post.planned_date}T${post.post_time.slice(0, 5)}`;
  return new Date(fromField(value)).getTime() > Date.now() ? value : "";
}

export function SchedulePanel({
  post,
  onChanged,
}: {
  post: Post;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const canSchedule = useCan("publish.schedule");
  const canConnect = useCan("accounts.connect");
  const { data, error, reload } = useLoaded<Job[]>(
    `/publishing/jobs?post_id=${post.id}`,
    (jobs) => jobs.some((j) => IN_MOTION.includes(j.status)),
  );
  const [chosen, setChosen] = useState<Record<string, boolean>>({});
  const [start] = useState(() => planned(post));
  const [problem, setProblem] = useState("");
  const [busy, setBusy] = useState(false);
  const stale = post.status === "scheduled" && !!data?.length && data.every((j) => j.status === "published");
  useEffect(() => {
    if (stale) void onChanged();
    // Once, when the last platform is done.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stale]);
  if (!data) return error ? <ErrorText text={error} /> : null;

  const open = post.platform_posts.filter((p) => !data.some((j) => j.platform === p.platform));
  const ready = open.filter((p) => p.account);
  const picked = ready.filter((p) => chosen[p.platform] ?? true);

  async function changed() {
    await reload();
    await onChanged();
  }

  async function send(form: FormData) {
    setBusy(true);
    setProblem("");
    try {
      await api("POST", `/posts/${post.id}/schedule`, {
        seen: post.seen,
        slots: picked.map((p) => {
          const at = String(form.get(`at_${p.platform}`) ?? "");
          return { platform: p.platform, at: at ? fromField(at) : null };
        }),
        first_posts: picked
          .filter((p) => form.get(`first_${p.platform}`) === "on")
          .map((p) => p.platform),
      });
      await changed();
    } catch (e) {
      setProblem(failure(e));
    }
    setBusy(false);
  }

  return (
    <section className="panel spaced">
      <h2>{t.title}</h2>
      {data.length > 0 && (
        <ul className="ideas">
          {data.map((job) => (
            <JobRow key={job.id} job={job} onChanged={changed} />
          ))}
        </ul>
      )}
      {canSchedule && post.status !== "published" && open.length > 0 && (
        <form
          method="post"
          onSubmit={(event) => {
            event.preventDefault();
            void send(new FormData(event.currentTarget));
          }}
        >
          <p>{t.intro}</p>
          {open.map((p) => {
            const on = chosen[p.platform] ?? true;
            return (
              <fieldset key={p.platform} className="part">
                {p.account ? (
                  <>
                    <label className="check">
                      <input
                        type="checkbox"
                        checked={on}
                        onChange={(e) =>
                          setChosen({ ...chosen, [p.platform]: e.target.checked })
                        }
                      />
                      <strong>
                        {m.integrations[p.platform]}: {p.account}
                      </strong>
                    </label>
                    {on && (
                      <>
                        <label>
                          {t.when}
                          <small>{t.emptyMeansNow}</small>
                          <input
                            type="datetime-local"
                            name={`at_${p.platform}`}
                            defaultValue={start}
                          />
                        </label>
                        {!p.first_post_done && (
                          <label className="check">
                            <input type="checkbox" name={`first_${p.platform}`} required />
                            {t.firstPost}
                          </label>
                        )}
                      </>
                    )}
                  </>
                ) : (
                  <p>
                    <strong>{m.integrations[p.platform]}</strong>: {t.noAccount}{" "}
                    {canConnect && <Link href="/accounts">{t.connect}</Link>}
                  </p>
                )}
              </fieldset>
            );
          })}
          <ErrorText text={problem} />
          {ready.length > 0 && <button disabled={busy || picked.length === 0}>{t.send}</button>}
        </form>
      )}
    </section>
  );
}
