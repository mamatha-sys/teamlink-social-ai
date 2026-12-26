"use client";

import { useParams } from "next/navigation";
import { useState } from "react";

import { ErrorText, Shell, useCan, useFailure } from "@/components/shell";
import { api, type Campaign } from "@/lib/api";
import { rupees } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { BriefForm } from "./brief-form";
import { PlanView } from "./plan-view";
import { PostsView } from "./posts-view";

const t = m.campaigns;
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
  return (
    <>
      <div className="title-row">
        <div>
          <h1>{campaign.name}</h1>
          <p className="who">
            {campaign.brand} · {t.statuses[status]}
          </p>
        </div>
        {canCreate && status !== "cancelled" && status !== "completed" && (
          <CancelButton onCancel={() => void act("cancel")} />
        )}
      </div>
      <ErrorText text={error || actionError} />
      {status in t.working && <Working campaign={campaign} onRetry={() => void act("retry")} />}
      {status === "brief_review" && canCreate && (
        <BriefForm campaign={campaign} onDone={() => void reload()} />
      )}
      {status === "active" && (
        <PostsView campaign={campaign} onRetry={() => act("retry")} onChanged={reload} />
      )}
      {status === "cancelled" && <p className="notice">{t.cancelled}</p>}
      {plan && status !== "planning" && (
        <PlanView campaign={campaign} plan={plan} onChanged={reload} />
      )}
      <Activity campaign={campaign} />
    </>
  );
}

export default function CampaignPage() {
  const { id } = useParams<{ id: string }>();
  return (
    <Shell>
      <CampaignView id={id} />
    </Shell>
  );
}
