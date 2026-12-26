"use client";

import Link from "next/link";
import { useState } from "react";

import { BarTable } from "@/components/bars";
import { ErrorText } from "@/components/shell";
import { Empty, PageHead } from "@/components/ui";
import type { Results } from "@/lib/api";
import { count, percent } from "@/lib/format";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.results;

function ResultsView() {
  const [days, setDays] = useState(30);
  const { data, error } = useLoaded<Results>(`/results?days=${days}`);
  return (
    <>
      <div className="choices" role="group" aria-label={t.period}>
        {[7, 30, 90].map((n) => (
          <button
            key={n}
            className={n === days ? "small" : "quiet small"}
            aria-pressed={n === days}
            onClick={() => setDays(n)}
          >
            {n} {t.days}
          </button>
        ))}
      </div>
      <ErrorText text={error} />
      {!data && !error && <p>{m.common.loading}</p>}
      {data?.posts.length === 0 && (
        <Empty icon="results" title={t.empty} text={t.emptyText} />
      )}
      {data && data.posts.length > 0 && <Tables data={data} />}
    </>
  );
}

function Tables({ data }: { data: Results }) {
  const name = (platform: string) => m.integrations[platform] ?? platform;
  return (
    <>
      {data.has_mock && <p className="notice">{t.mock}</p>}
      <h2>{t.byPlatform}</h2>
      <div className="columns">
        <section className="panel">
          <h3>{t.views}</h3>
          <BarTable
            head={[t.platform, t.views]}
            show={count}
            rows={data.platforms.map((p) => ({
              key: p.platform,
              label: `${name(p.platform)} (${p.posts})`,
              value: p.views,
            }))}
          />
        </section>
        <section className="panel">
          <h3>{t.perView}</h3>
          <BarTable
            head={[t.platform, t.perView]}
            show={percent}
            rows={data.platforms.map((p) => ({
              key: p.platform,
              label: name(p.platform),
              value: p.interactions_per_view,
            }))}
          />
        </section>
      </div>
      <section className="panel spaced">
        <h2>{t.byPost}</h2>
        <div className="table">
          <table>
            <thead>
              <tr>
                <th>{t.post}</th>
                <th className="num">{t.views}</th>
                <th className="num">{t.reach}</th>
                <th className="num">{t.likes}</th>
                <th className="num">{t.comments}</th>
                <th className="num">{t.shares}</th>
                <th className="num">{t.saves}</th>
                <th className="num">{t.rate}</th>
              </tr>
            </thead>
            <tbody>
              {data.posts.map((p) => (
                <tr key={`${p.post_id}${p.platform}`}>
                  <td>
                    <Link href={`/posts/${p.post_id}`} lang={p.language}>
                      {p.title}
                    </Link>
                    <small>
                      {name(p.platform)} · {m.campaigns.formats[p.format]}
                      {p.is_mock && <> <span className="tag-mock">{m.home.mock}</span></>}
                    </small>
                  </td>
                  <td className="num">{count(p.views)}</td>
                  <td className="num">{count(p.reach)}</td>
                  <td className="num">{count(p.likes)}</td>
                  <td className="num">{count(p.comments)}</td>
                  <td className="num">{count(p.shares)}</td>
                  <td className="num">{count(p.saves)}</td>
                  <td className="num">{percent(p.engagement_rate)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <small>{t.dash}</small>
        <small>{t.how}</small>
      </section>
    </>
  );
}

export default function ResultsPage() {
  return (
    <>
      <PageHead title={t.title} text={t.intro} />
      <ResultsView />
    </>
  );
}
