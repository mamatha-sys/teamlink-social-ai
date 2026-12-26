"use client";

import { useCallback, useEffect, useState } from "react";

import { ErrorText, useFailure } from "@/components/shell";
import { PageHead, Pill } from "@/components/ui";
import { api, type Integration, type SystemStatus } from "@/lib/api";
import { m } from "@/lib/messages";

const t = m.home;
const PUBLISHING = ["storage", "youtube", "instagram", "facebook"];
const MAKING = ["llm", "review_llm", "image", "tts", "stock"];

function Group({
  title,
  integrations,
  keys,
}: {
  title: string;
  integrations: Integration[];
  keys: string[];
}) {
  return (
    <>
      <h2>{title}</h2>
      <div className="columns">
        {integrations
          .filter((i) => keys.includes(i.key))
          .map((i) => (
            <section key={i.key} className="panel">
              <div className="head-row">
                <h3>{m.integrations[i.key] ?? i.key}</h3>
                {i.is_mock ? (
                  <span className="tag-mock">{t.mock}</span>
                ) : (
                  <Pill tone="good">{t.live}</Pill>
                )}
              </div>
              <span className="who">{t.uses[i.key]}</span>
              {i.is_mock && (
                <small>
                  {t.guide} {t.connect[i.key]}
                </small>
              )}
            </section>
          ))}
      </div>
    </>
  );
}

function Status() {
  const failure = useFailure();
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);

  const check = useCallback(async () => {
    try {
      setStatus(await api<SystemStatus>("GET", "/system/status"));
      setError("");
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }, [failure]);

  useEffect(() => {
    // The state is set after the request finishes, not while the effect runs.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void check();
  }, [check]);

  return (
    <>
      <PageHead title={t.title} text={t.intro}>
        <button
          className="quiet"
          onClick={() => {
            setBusy(true);
            void check();
          }}
          disabled={busy}
        >
          {busy ? t.checking : t.refresh}
        </button>
      </PageHead>
      <ErrorText text={error} />
      {status && (
        <>
          <Group title={t.groups.make} integrations={status.integrations} keys={MAKING} />
          <Group title={t.groups.publish} integrations={status.integrations} keys={PUBLISHING} />
          <section className="panel spaced">
            <h2>{t.services}</h2>
            <ul className="rows">
              {Object.entries(status.checks).map(([key, ok]) => (
                <li key={key}>
                  <span>{m.checks[key] ?? key}</span>
                  <Pill tone={ok ? "good" : "bad"}>{ok ? t.working : t.failing}</Pill>
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </>
  );
}

export default function SystemPage() {
  return (
    <>
      <Status />
    </>
  );
}
