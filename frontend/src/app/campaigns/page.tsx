"use client";

import Link from "next/link";

import { Icon } from "@/components/icons";
import { ErrorText, useCan } from "@/components/shell";
import { Empty, PageHead, Pill } from "@/components/ui";
import type { CampaignRow } from "@/lib/api";
import { day } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { campaignTone } from "./tone";

const t = m.campaigns;

function Progress({ campaign }: { campaign: CampaignRow }) {
  if (campaign.posts === 0) return null;
  return (
    <span style={{ width: "100%" }}>
      <small>
        {campaign.published}/{campaign.posts} {t.published}
        {campaign.waiting > 0 && ` · ${campaign.waiting} ${t.waiting}`}
      </small>
      <span className="meter" style={{ display: "block" }} aria-hidden="true">
        <span style={{ width: `${(100 * campaign.published) / campaign.posts}%` }} />
      </span>
    </span>
  );
}

export default function CampaignsPage() {
  const { data, error } = useLoaded<CampaignRow[]>("/campaigns");
  const canCreate = useCan("campaign.create");
  const add = canCreate && (
    <Link className="button" href="/campaigns/new">
      <Icon name="plus" size={18} />
      {t.add}
    </Link>
  );
  return (
    <>
      <PageHead title={t.title} text={t.intro}>
        {data && data.length > 0 && add}
      </PageHead>
      <ErrorText text={error} />
      {!data && !error && <p>{m.common.loading}</p>}
      {data?.length === 0 && (
        <Empty icon="campaign" title={t.empty} text={t.emptyText}>
          {add}
        </Empty>
      )}
      <div className="cards">
        {data?.map((c) => (
          <Link key={c.id} className="card" href={`/campaigns/${c.id}`}>
            <span className="card-body">
              <Pill tone={campaignTone(c)}>
                {c.error_code ? m.posts.stopped : t.statuses[c.status]}
              </Pill>
              <h3>{c.name}</h3>
              <span className="who">
                {c.brand}
                <br />
                {day(c.start_date)} – {day(c.end_date)}
              </span>
              {c.error_code && <small className="bad">{errorText(c.error_code)}</small>}
              <Progress campaign={c} />
            </span>
          </Link>
        ))}
      </div>
    </>
  );
}
