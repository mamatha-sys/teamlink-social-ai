"use client";

import { useState } from "react";

import { Shell } from "@/components/shell";
import type { SystemStatus } from "@/lib/api";
import { m } from "@/lib/messages";

function StatusView({ status, recheck }: { status: SystemStatus; recheck: () => Promise<void> }) {
  const [busy, setBusy] = useState(false);

  async function check() {
    setBusy(true);
    await recheck();
    setBusy(false);
  }

  return (
    <>
      <h1>{m.home.title}</h1>
      <p>{m.home.intro}</p>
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
      <button onClick={check} disabled={busy}>
        {busy ? m.home.checking : m.home.refresh}
      </button>
    </>
  );
}

export default function HomePage() {
  return <Shell>{(status, recheck) => <StatusView status={status} recheck={recheck} />}</Shell>;
}
