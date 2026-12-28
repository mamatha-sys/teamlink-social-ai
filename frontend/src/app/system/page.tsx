"use client";

import { useCallback, useEffect, useState } from "react";

import { ErrorText, useFailure } from "@/components/shell";
import { PageHead, Pill } from "@/components/ui";
import { api, type Connections, type SystemStatus } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

import { Services } from "./services";

const t = m.home;
function Status() {
  const failure = useFailure();
  const [status, setStatus] = useState<SystemStatus | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(true);
  const connections = useLoaded<Connections>("/connections");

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
      <ErrorText text={error || connections.error} />
      {connections.data && (
        <Services
          data={connections.data}
          onChanged={async () => {
            await connections.reload();
            // The frame reads the MOCK line at the top again.
            window.dispatchEvent(new Event("connections-changed"));
          }}
        />
      )}
      {status && (
        <>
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
