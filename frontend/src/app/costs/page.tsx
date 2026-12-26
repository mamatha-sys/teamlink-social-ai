"use client";

import Link from "next/link";
import { useState } from "react";

import { BarTable } from "@/components/bars";
import { str, TextField } from "@/components/fields";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { PageHead } from "@/components/ui";
import { api, type Costs } from "@/lib/api";
import { rupees } from "@/lib/format";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.costs;
const money = (value: number | null) => rupees(value ?? 0);

function monthName(month: string): string {
  return new Date(`${month}-01T00:00:00Z`).toLocaleDateString("en-IN", {
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
}

function Limits({ costs, onSaved }: { costs: Costs; onSaved: () => Promise<void> }) {
  const failure = useFailure();
  const [note, setNote] = useState("");
  const [error, setError] = useState("");

  async function save(form: FormData) {
    setNote("");
    setError("");
    try {
      await api("PUT", "/costs/limits", {
        monthly_cap_inr: Number(str(form, "month")),
        campaign_cap_inr: Number(str(form, "campaign")),
      });
      setNote(m.common.saved);
      await onSaved();
    } catch (e) {
      setError(failure(e));
    }
  }

  return (
    <form
      className="panel spaced"
      method="post"
      onSubmit={(event) => {
        event.preventDefault();
        void save(new FormData(event.currentTarget));
      }}
    >
      <h2>{t.limits}</h2>
      <p>{t.limitsHint}</p>
      <div className="columns">
        <TextField
          label={t.monthly}
          name="month"
          type="number"
          min={0}
          max={1000000}
          required
          defaultValue={costs.monthly_cap_inr}
        />
        <TextField
          label={t.perCampaign}
          name="campaign"
          type="number"
          min={0}
          max={1000000}
          required
          defaultValue={costs.campaign_cap_inr}
        />
      </div>
      <ErrorText text={error} />
      {note && <p className="good">{note}</p>}
      <button>{m.common.save}</button>
    </form>
  );
}

function CostsView() {
  const canChange = useCan("budget.manage");
  const { data, error, reload } = useLoaded<Costs>("/costs");
  if (!data) return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  const used = data.month_inr + data.reserved_inr;
  const share = data.monthly_cap_inr ? Math.min(1, used / data.monthly_cap_inr) : 1;
  return (
    <>
      <ErrorText text={error} />
      {data.warning && <p className="notice">{t.warning}</p>}
      <div className="tiles">
        <section className="panel tile">
          {t.month}
          <strong>{rupees(data.month_inr)}</strong>
          <small>
            {t.of} {rupees(data.monthly_cap_inr)}
          </small>
          <div className={data.warning ? "meter high" : "meter"} aria-hidden="true">
            <span style={{ width: `${share * 100}%` }} />
          </div>
        </section>
        <section className="panel tile">
          {t.left}
          <strong>{rupees(Math.max(0, data.monthly_cap_inr - used))}</strong>
          {data.reserved_inr > 0 && (
            <small>
              {t.running} {rupees(data.reserved_inr)}
            </small>
          )}
        </section>
      </div>
      {data.by_category.length === 0 ? (
        <p>{t.none}</p>
      ) : (
        <div className="columns">
          <section className="panel">
            <h2>{t.byCategory}</h2>
            <BarTable
              head={["", t.amount]}
              show={money}
              rows={data.by_category.map((c) => ({
                key: c.key,
                label: t.categories[c.key] ?? c.key,
                value: c.inr,
              }))}
            />
          </section>
          <section className="panel">
            <h2>{t.byProvider}</h2>
            <BarTable
              head={["", t.amount]}
              show={money}
              rows={data.by_provider.map((c) => ({
                key: c.key,
                label: t.providers[c.key] ?? c.key,
                value: c.inr,
              }))}
            />
          </section>
        </div>
      )}
      {data.campaigns.length > 0 && (
        <section className="panel spaced">
          <h2>{t.byCampaign}</h2>
          <div className="table">
            <table>
              <thead>
                <tr>
                  <th>{t.campaign}</th>
                  <th className="num">{t.posts}</th>
                  <th className="num">{t.thisMonth}</th>
                  <th className="num">{t.total}</th>
                  <th className="num">{t.campaignLimit}</th>
                </tr>
              </thead>
              <tbody>
                {data.campaigns.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <Link href={`/campaigns/${c.id}`}>{c.name}</Link>
                    </td>
                    <td className="num">{c.posts}</td>
                    <td className="num">{rupees(c.month_inr)}</td>
                    <td className="num">{rupees(c.total_inr)}</td>
                    <td className="num">{rupees(c.cap_inr)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
      <section className="panel spaced">
        <h2>{t.lastMonths}</h2>
        <BarTable
          head={[t.monthName, t.amount]}
          show={money}
          rows={data.months.map((x) => ({ key: x.month, label: monthName(x.month), value: x.inr }))}
        />
      </section>
      {canChange && <Limits costs={data} onSaved={reload} />}
    </>
  );
}

export default function CostsPage() {
  return (
    <>
      <PageHead title={t.title} />
      <CostsView />
    </>
  );
}
