"use client";

import { useCallback, useEffect, useState } from "react";

import { ErrorText, Shell, useFailure } from "@/components/shell";
import { api, type SystemStatus } from "@/lib/api";
import { m } from "@/lib/messages";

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
      <h1>{m.home.title}</h1>
      <ErrorText text={error} />
      {status && (
        <div className="columns">
          <section className="panel">
            <h2>{m.home.services}</h2>
            <ul className="rows">
              {Object.entries(status.checks).map(([key, ok]) => (
                <li key={key}>
                  <span>{m.checks[key] ?? key}</span>
                  <span className={ok ? "good" : "bad"}>
                    {ok ? m.home.working : m.home.failing}
                  </span>
                </li>
              ))}
            </ul>
          </section>
          <section className="panel">
            <h2>{m.home.connections}</h2>
            <ul className="rows">
              {status.integrations.map((i) => (
                <li key={i.key}>
                  <span>{m.integrations[i.key] ?? i.key}</span>
                  {i.is_mock ? (
                    <span className="tag-mock">{m.home.mock}</span>
                  ) : (
                    <span className="good">{m.home.live}</span>
                  )}
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
      <button
        onClick={() => {
          setBusy(true);
          void check();
        }}
        disabled={busy}
      >
        {busy ? m.home.checking : m.home.refresh}
      </button>
    </>
  );
}

export default function SystemPage() {
  return (
    <Shell>
      <Status />
    </Shell>
  );
}
