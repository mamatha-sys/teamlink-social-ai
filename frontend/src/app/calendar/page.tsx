"use client";

import Link from "next/link";
import { useState } from "react";

import { Icon } from "@/components/icons";
import { ErrorText } from "@/components/shell";
import { PageHead, Pill, type Tone } from "@/components/ui";
import type { PostSummary } from "@/lib/api";
import { indiaDay, toField } from "@/lib/format";
import { m, postStatus, postTone } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.calendar;
const DAY = 86_400_000;
const iso = (date: Date) => date.toISOString().slice(0, 10);
// 5 January 2026 is a Monday.
const WEEKDAYS = Array.from({ length: 7 }, (_, i) =>
  new Date(Date.UTC(2026, 0, 5 + i)).toLocaleDateString("en-IN", {
    weekday: "short",
    timeZone: "UTC",
  }),
);

/** Whole weeks, Monday first, that cover the month "2027-01". */
function daysOf(month: string): string[] {
  const first = new Date(`${month}-01T00:00:00Z`);
  const last = new Date(Date.UTC(first.getUTCFullYear(), first.getUTCMonth() + 1, 0));
  const start = first.getTime() - ((first.getUTCDay() + 6) % 7) * DAY;
  const weeks = Math.ceil((last.getTime() - start + DAY) / (7 * DAY));
  return Array.from({ length: weeks * 7 }, (_, i) => iso(new Date(start + i * DAY)));
}

function move(month: string, by: number): string {
  const date = new Date(`${month}-01T00:00:00Z`);
  date.setUTCMonth(date.getUTCMonth() + by);
  return iso(date).slice(0, 7);
}

const dayOf = (p: PostSummary) => (p.goes_out_at ? indiaDay(p.goes_out_at) : p.planned_date);
const timeOf = (p: PostSummary) =>
  p.goes_out_at ? toField(p.goes_out_at).slice(11) : p.post_time.slice(0, 5);

function Month({ month, posts }: { month: string; posts: PostSummary[] }) {
  const today = indiaDay(new Date());
  return (
    <div className="month">
      {WEEKDAYS.map((name) => (
        <div key={name} className="weekday">
          {name}
        </div>
      ))}
      {daysOf(month).map((date) => {
        const here = posts
          .filter((p) => dayOf(p) === date)
          .sort((a, b) => timeOf(a).localeCompare(timeOf(b)));
        const kind = [
          "cell",
          date.startsWith(month) ? "" : "out",
          date === today ? "today" : "",
          here.length ? "" : "none",
        ];
        return (
          <div key={date} className={kind.filter(Boolean).join(" ")}>
            <b>{Number(date.slice(8))}</b>
            {here.map((p) => (
              <Link
                key={p.id}
                href={`/posts/${p.id}`}
                className={`event ${postTone(p)}`}
                title={`${p.title}: ${p.error_code ? m.posts.stopped : postStatus(p)}`}
              >
                {timeOf(p)} <span lang={p.language}>{p.title}</span>
              </Link>
            ))}
          </div>
        );
      })}
    </div>
  );
}

export default function CalendarPage() {
  const { data, error } = useLoaded<PostSummary[]>("/posts");
  const [month, setMonth] = useState(() => indiaDay(new Date()).slice(0, 7));
  const posts = data?.filter((p) => p.status !== "rejected") ?? [];
  const title = new Date(`${month}-01T00:00:00Z`).toLocaleDateString("en-IN", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
  return (
    <>
      <PageHead title={t.title} text={t.intro} />
      <ErrorText text={error} />
      <div className="page-head">
        <h2 style={{ fontSize: "1.2rem", margin: 0 }} aria-live="polite">
          {title}
        </h2>
        <div className="actions">
          <button
            className="quiet small"
            onClick={() => setMonth(move(month, -1))}
            aria-label={t.previous}
          >
            <Icon name="left" size={18} />
          </button>
          <button
            className="quiet small"
            onClick={() => setMonth(indiaDay(new Date()).slice(0, 7))}
          >
            {t.today}
          </button>
          <button
            className="quiet small"
            onClick={() => setMonth(move(month, 1))}
            aria-label={t.next}
          >
            <Icon name="right" size={18} />
          </button>
        </div>
      </div>
      {data ? <Month month={month} posts={posts} /> : !error && <p>{m.common.loading}</p>}
      {data && !posts.some((p) => dayOf(p).startsWith(month)) && (
        <p style={{ marginTop: "1rem" }}>{t.empty}</p>
      )}
      <p className="actions" style={{ marginTop: "1rem" }}>
        {Object.entries(t.legend).map(([tone, text]) => (
          <Pill key={tone} tone={tone as Tone}>
            {text}
          </Pill>
        ))}
      </p>
    </>
  );
}
