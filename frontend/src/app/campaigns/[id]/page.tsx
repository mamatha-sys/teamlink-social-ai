"use client";

import { useParams } from "next/navigation";
import { useState } from "react";

import { ErrorText, useCan, useFailure } from "@/components/shell";
import { PageHead, Pill, Steps, Tabs } from "@/components/ui";
import { api, type Campaign } from "@/lib/api";
import { day, rupees } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { campaignTone } from "../tone";
import { BriefForm } from "./brief-form";
import { PlanView } from "./plan-view";
import { PostsView } from "./posts-view";

const t = m.campaigns;
const STAGE: Record<string, number> = { planning: 1, plan_review: 1, active: 2, completed: 3 };
const isWorking = (c: Campaign) => c.status in t.working && !c.error_code;

function Working({ campaign, onRetry }: { campaign: Campaign; onRetry: () => void }) {
  return (
    <section className="panel spaced" aria-live="polite">
      {campaign.error_code ? (
        <>
          <ErrorText text={errorText(campaign.error_code)} />
          <button onClick={onRetry}>{t.retry}</button>
        </>
      ) : (
        <>
          <p>
            <strong>{t.working[campaign.status]}</strong> {t.workingHint}
          </p>
          <button className="quiet small" onClick={onRetry}>
            {t.stuck}
          </button>
        </>
      )}
    </section>
  );
}

function Activity({ campaign }: { campaign: Campaign }) {
  const { spending } = campaign;
  return (
    <div className="columns">
      <section className="panel">
        <h2>{t.cost}</h2>
        <ul className="rows">
          <li>
            <span>{t.costCampaign}</span>
            <span>
              {rupees(spending.campaign_inr)} {t.of} {rupees(spending.campaign_cap_inr)}
            </span>
          </li>
          <li>
            <span>{t.costMonth}</span>
            <span>
              {rupees(spending.month_inr)} {t.of} {rupees(spending.month_cap_inr)}
            </span>
          </li>
        </ul>
      </section>
      <section className="panel">
        <h2>{t.activity}</h2>
        <ul className="rows">
          {campaign.runs.map((run, i) => (
            <li key={i}>
              <span>
                {t.steps[run.step.split(":")[0]] ?? run.step}
                <small>
                  {run.agent} {run.name}
                </small>
              </span>
              <span>
                {t.runStatuses[run.status] ?? run.status}{" "}
                {run.is_mock ? (
                  <span className="tag-mock">{m.home.mock}</span>
                ) : (
                  rupees(run.cost_inr)
                )}
              </span>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function CancelButton({ onCancel }: { onCancel: () => void }) {
  const [sure, setSure] = useState(false);
  if (!sure) {
    return (
      <button className="quiet small" onClick={() => setSure(true)}>
        {t.cancelCampaign}
      </button>
    );
  }
  return (
    <div className="actions">
      <span>{t.cancelSure}</span>
      <button className="small danger" onClick={onCancel}>
        {t.cancelYes}
      </button>
      <button className="quiet small" onClick={() => setSure(false)}>
        {t.cancelNo}
      </button>
    </div>
  );
}

function CampaignView({ id }: { id: string }) {
  const failure = useFailure();
  const canCreate = useCan("campaign.create");
  const { data: campaign, error, reload } = useLoaded<Campaign>(`/campaigns/${id}`, isWorking);
  const [actionError, setActionError] = useState("");
  const [tab, setTab] = useState<"posts" | "plan" | "work" | null>(null);

  async function act(action: "retry" | "cancel") {
    setActionError("");
    try {
      await api("POST", `/campaigns/${id}/${action}`);
    } catch (e) {
      setActionError(failure(e));
    }
    await reload();
  }

  if (!campaign) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  const { status, plan } = campaign;
  const written = ["active", "completed"].includes(status);
  const tabs = [
    ...(written ? [{ key: "posts" as const, label: t.tabs.posts }] : []),
    ...(plan && status !== "planning" ? [{ key: "plan" as const, label: t.tabs.plan }] : []),
    { key: "work" as const, label: t.tabs.work },
  ];
  // While something is asked of the person, that comes first.
  const shown = tabs.find((x) => x.key === tab)?.key ?? tabs[0].key;
  return (
    <>
      <PageHead
        title={campaign.name}
        back={{ href: "/campaigns", label: t.back }}
        text={
          <span className="actions">
            <Pill tone={campaignTone(campaign)}>{t.statuses[status]}</Pill>
            {campaign.brand} · {day(campaign.start_date)} – {day(campaign.end_date)}
          </span>
        }
      >
        {canCreate && status !== "cancelled" && status !== "completed" && (
          <CancelButton onCancel={() => void act("cancel")} />
        )}
      </PageHead>
      {status !== "cancelled" && <Steps names={t.stages} at={STAGE[status] ?? 0} />}
      <ErrorText text={error || actionError} />
      {status in t.working && <Working campaign={campaign} onRetry={() => void act("retry")} />}
      {status === "cancelled" && <p className="notice">{t.cancelled}</p>}
      {status === "brief_review" && canCreate ? (
        <BriefForm campaign={campaign} onDone={() => void reload()} />
      ) : (
        <>
          <Tabs label={campaign.name} tabs={tabs} current={shown} onChange={setTab} />
          {shown === "posts" && (
            <PostsView campaign={campaign} onRetry={() => act("retry")} onChanged={reload} />
          )}
          {shown === "plan" && plan && (
            <PlanView campaign={campaign} plan={plan} onChanged={reload} />
          )}
          {shown === "work" && <Activity campaign={campaign} />}
        </>
      )}
    </>
  );
}

export default function CampaignPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <>
      <CampaignView id={id} />
    </>
  );
}
