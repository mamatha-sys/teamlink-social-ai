"use client";

import Link from "next/link";

import { Icon } from "@/components/icons";
import { PostRow } from "@/components/post-row";
import { ErrorText, useCan, useMe } from "@/components/shell";
import { PageHead, Pill, Platforms } from "@/components/ui";
import type {
  Account,
  Attention,
  BrandSummary,
  CampaignRow,
  Costs,
  Job,
  PostSummary,
  Results,
} from "@/lib/api";
import { count, moment, rupees } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { campaignTone } from "./campaigns/tone";

const t = m.dashboard;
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
      <div className="links">
        {data.map((a) => (
          <Link key={a.kind} href={WHERE[a.kind] ?? "/"}>
            <span className="actions">
              <Icon name="warning" size={18} />
              {m.attention.kinds[a.kind] ?? a.kind}
            </span>
            <span className="who">
              {["stopped", "budget"].includes(a.kind) ? "" : (a.detail ?? a.count)}
            </span>
          </Link>
        ))}
      </div>
    </section>
  );
}

function Numbers({ waiting, coming }: { waiting: number; coming: number }) {
  const results = useLoaded<Results>("/results?days=30");
  const costs = useLoaded<Costs>("/costs");
  const views = results.data?.platforms.reduce<number | null>(
    (sum, p) => (p.views === null ? sum : (sum ?? 0) + p.views),
    null,
  );
  const spent = costs.data;
  return (
    <div className="tiles">
      <Link className={waiting ? "panel tile wait" : "panel tile"} href="/approvals">
        {t.waiting}
        <strong>{waiting}</strong>
        <small>{t.waitingNote}</small>
      </Link>
      <Link className="panel tile" href="/schedule">
        {t.coming}
        <strong>{coming}</strong>
        <small>{t.comingNote}</small>
      </Link>
      {results.data && (
        <>
          <Link className="panel tile" href="/results">
            {t.published}
            <strong>{new Set(results.data.posts.map((p) => p.post_id)).size}</strong>
            <small>{t.last30}</small>
          </Link>
          <Link className="panel tile" href="/results">
            <span>
              {t.views} {results.data.has_mock && <span className="tag-mock">{m.home.mock}</span>}
            </span>
            <strong>{count(views ?? null)}</strong>
            <small>{t.last30}</small>
          </Link>
        </>
      )}
      {spent && (
        <Link className="panel tile" href="/costs">
          {t.cost}
          <strong>{rupees(spent.month_inr)}</strong>
          <small>
            {t.of} {rupees(spent.monthly_cap_inr)}
          </small>
        </Link>
      )}
    </div>
  );
}

function GetStarted({ steps }: { steps: { key: string; done: boolean; href: string }[] }) {
  const next = steps.findIndex((s) => !s.done);
  if (next < 0) return null;
  return (
    <section className="panel spaced">
      <h2>{t.startTitle}</h2>
      <p className="who">{t.startText}</p>
      <ol className="plain start">
        {steps.map((s, i) => (
          <li key={s.key} className={s.done ? "done" : undefined}>
            <span className="dot">{s.done ? <Icon name="check" size={16} /> : i + 1}</span>
            <span>
              <strong>{t.start[s.key][0]}</strong>
              <small>{t.start[s.key][1]}</small>
            </span>
            {i === next && (
              <Link className="button small" href={s.href}>
                {t.go}
              </Link>
            )}
          </li>
        ))}
      </ol>
    </section>
  );
}

function Dashboard() {
  const me = useMe();
  const canCreate = useCan("campaign.create");
  const brands = useLoaded<BrandSummary[]>("/brands");
  const accounts = useLoaded<Account[]>("/accounts");
  const campaigns = useLoaded<CampaignRow[]>("/campaigns");
  const posts = useLoaded<PostSummary[]>("/posts");
  const todo = useLoaded<PostSummary[]>("/posts?todo=true");
  const jobs = useLoaded<Job[]>("/publishing/jobs");
  const error =
    brands.error || accounts.error || campaigns.error || posts.error || todo.error || jobs.error;
  if (
    !brands.data ||
    !accounts.data ||
    !campaigns.data ||
    !posts.data ||
    !todo.data ||
    !jobs.data
  ) {
    return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  }

  const waiting = todo.data.filter((p) => p.status === "awaiting_approval");
  const coming = jobs.data
    .filter((j) => j.status === "scheduled")
    .sort((a, b) => a.scheduled_at.localeCompare(b.scheduled_at));
  const open = campaigns.data.filter((c) => !["cancelled", "completed"].includes(c.status));
  const planned = campaigns.data.find((c) => c.status === "active") ?? open[0];
  const words = todo.data[0] ?? posts.data[0];
  const finished = posts.data.some((p) => ["approved", "scheduled", "published"].includes(p.status));
  const timed = posts.data.some((p) => ["scheduled", "published"].includes(p.status));
  const campaignPage = planned ? `/campaigns/${planned.id}` : "/campaigns/new";

  return (
    <>
      <PageHead title={`${t.hello}, ${me?.full_name.split(" ")[0] ?? ""}`} text={t.intro}>
        {canCreate && (
          <Link className="button" href="/campaigns/new">
            <Icon name="plus" size={18} />
            {m.campaigns.add}
          </Link>
        )}
      </PageHead>
      <ErrorText text={error} />
      <Numbers waiting={waiting.length} coming={new Set(coming.map((j) => j.post_id)).size} />
      {canCreate && (
        <GetStarted
          steps={[
            { key: "brand", done: brands.data.length > 0, href: "/brands/new" },
            { key: "account", done: accounts.data.length > 0, href: "/accounts" },
            { key: "campaign", done: open.length > 0, href: "/campaigns/new" },
            { key: "plan", done: posts.data.length > 0, href: campaignPage },
            { key: "post", done: finished, href: words ? `/posts/${words.id}` : campaignPage },
            { key: "publish", done: timed, href: "/approvals" },
          ]}
        />
      )}
      <NeedsAttention />
      <div className="wide-left">
        <section className="panel">
          <div className="head-row">
            <h2>{t.nextUp}</h2>
            <Link href="/approvals">{t.all}</Link>
          </div>
          {waiting.length === 0 && <p className="who">{t.nextUpNone}</p>}
          <ul className="plain">
            {waiting.slice(0, 4).map((post) => (
              <PostRow key={post.id} post={post} action={m.posts.open} />
            ))}
          </ul>
        </section>
        <div>
          <section className="panel spaced">
            <div className="head-row">
              <h2>{t.schedule}</h2>
              <Link href="/schedule">{t.all}</Link>
            </div>
            {coming.length === 0 && <p className="who">{t.scheduleNone}</p>}
            <div className="links">
              {coming.slice(0, 4).map((job) => (
                <Link key={job.id} href={`/posts/${job.post_id}`}>
                  <span>
                    {job.title}
                    <Platforms names={[job.platform]} />
                  </span>
                  <small>{moment(job.scheduled_at)}</small>
                </Link>
              ))}
            </div>
          </section>
          {open.length > 0 && (
            <section className="panel">
              <div className="head-row">
                <h2>{t.campaigns}</h2>
                <Link href="/campaigns">{t.all}</Link>
              </div>
              <div className="links">
                {open.slice(0, 4).map((c) => (
                  <Link key={c.id} href={`/campaigns/${c.id}`}>
                    <span>
                      {c.name}
                      {c.posts > 0 && (
                        <small>
                          {c.published}/{c.posts} {m.campaigns.published}
                        </small>
                      )}
                    </span>
                    <Pill tone={campaignTone(c)}>
                      {c.error_code ? errorText(c.error_code) : m.campaigns.statuses[c.status]}
                    </Pill>
                  </Link>
                ))}
              </div>
            </section>
          )}
        </div>
      </div>
    </>
  );
}

export default function HomePage() {
  return <Dashboard />;
}
