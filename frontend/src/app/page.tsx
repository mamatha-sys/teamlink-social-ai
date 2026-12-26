"use client";

import Link from "next/link";

import { ErrorText, Shell, useCan } from "@/components/shell";
import type { Attention, CampaignSummary } from "@/lib/api";
import { day } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const WHERE: Record<string, string> = {
  stopped: "/schedule",
  accounts: "/accounts",
  publishing: "/schedule",
  manual: "/schedule",
  posts: "/approvals",
  unscheduled: "/approvals",
  budget: "/costs",
};

function NeedsAttention() {
  const { data } = useLoaded<Attention[]>("/attention");
  if (!data?.length) return null;
  return (
    <section className="panel spaced">
      <h2>{m.attention.title}</h2>
      <ul className="rows">
        {data.map((a) => (
          <li key={a.kind}>
            <Link href={WHERE[a.kind] ?? "/"}>{m.attention.kinds[a.kind] ?? a.kind}</Link>
            <span>{["stopped", "budget"].includes(a.kind) ? "" : (a.detail ?? a.count)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Campaigns() {
  const { data, error } = useLoaded<CampaignSummary[]>("/campaigns");
  const canCreate = useCan("campaign.create");
  return (
    <>
      <div className="title-row">
        <h1>{m.campaigns.title}</h1>
        {canCreate && (
          <Link className="button" href="/campaigns/new">
            {m.campaigns.add}
          </Link>
        )}
      </div>
      <ErrorText text={error} />
      {data?.length === 0 && <p>{m.campaigns.empty}</p>}
      {data && data.length > 0 && (
        <ul className="rows panel">
          {data.map((c) => (
            <li key={c.id}>
              <span>
                <Link href={`/campaigns/${c.id}`}>{c.name}</Link>
                <small>
                  {c.brand}, {day(c.start_date)} – {day(c.end_date)}
                </small>
              </span>
              <span className={c.error_code ? "bad" : ""}>
                {c.error_code ? errorText(c.error_code) : m.campaigns.statuses[c.status]}
              </span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default function HomePage() {
  return (
    <Shell>
      <NeedsAttention />
      <Campaigns />
    </Shell>
  );
}
