"use client";

import Link from "next/link";
import { type FormEvent, useState } from "react";

import { ErrorText, useFailure } from "@/components/shell";
import { Pill } from "@/components/ui";
import { api, type Connection, type Connections } from "@/lib/api";
import { m } from "@/lib/messages";

const t = m.connections;
const GROUPS = [
  { title: t.groups.ai, services: ["claude", "gemini"] },
  { title: t.groups.media, services: ["flux", "sarvam", "pexels", "r2"] },
  { title: t.groups.social, services: ["google", "meta"] },
];

function Card({
  connection,
  data,
  onChanged,
}: {
  connection: Connection;
  data: Connections;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const [open, setOpen] = useState(false);
  const [sure, setSure] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const about = t.services[connection.service];
  if (!about) return null;
  const redirect =
    connection.service === "google"
      ? data.redirect_google
      : connection.service === "meta"
        ? data.redirect_meta
        : "";

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setBusy(true);
    setError("");
    setDone("");
    try {
      const { checked } = await api<{ checked: string }>(
        "PUT",
        `/connections/${connection.service}`,
        { values },
      );
      form.reset();
      setDone(checked === "accepted" ? t.accepted : t.notChecked);
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }

  async function remove() {
    setError("");
    setDone("");
    try {
      await api("DELETE", `/connections/${connection.service}`);
      setSure(false);
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
  }

  return (
    <section className="panel spaced" id={connection.service}>
      <div className="head-row">
        <h3>{about.name}</h3>
        {connection.source === "off" ? (
          <span className="tag-mock">
            {connection.service === "r2" ? t.localFiles : t.notConnected}
          </span>
        ) : (
          <Pill tone="good">{connection.source === "app" ? t.connected : t.fromEnv}</Pill>
        )}
      </div>
      <p className="who">{about.use}</p>
      {data.can_edit && (
        <div className="actions">
          <button
            className={open ? "quiet small" : "small"}
            aria-expanded={open}
            onClick={() => setOpen(!open)}
          >
            {open ? t.close : connection.source === "off" ? t.connect : t.change}
          </button>
          {connection.source === "app" &&
            (sure ? (
              <button className="small danger" onClick={() => void remove()}>
                {t.removeSure}
              </button>
            ) : (
              <button className="quiet small" onClick={() => setSure(true)}>
                {t.remove}
              </button>
            ))}
        </div>
      )}
      {open && (
        <form method="post" onSubmit={save}>
          <h4 lang="te">{t.how}</h4>
          <ol lang="te">
            {about.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <p>
            <a href={about.link} target="_blank" rel="noreferrer">
              {about.link}
            </a>
          </p>
          {redirect && (
            <p>
              {t.redirect}
              <br />
              <code className="copy">{redirect}</code>
            </p>
          )}
          {connection.fields.map((field) => (
            <label key={field.name}>
              {t.fields[field.name]}
              <input
                name={field.name}
                type={field.secret ? "password" : "text"}
                autoComplete={field.secret ? "new-password" : "off"}
                spellCheck={false}
                required={!field.filled}
                maxLength={500}
                placeholder={
                  field.filled
                    ? field.secret
                      ? `${t.keep} (${t.ending} ${field.shown || "••••"})`
                      : field.shown
                    : ""
                }
              />
            </label>
          ))}
          <button disabled={busy}>{busy ? t.saving : t.save}</button>
          {(connection.service === "google" || connection.service === "meta") && (
            <p>
              <Link href="/accounts">{t.accounts}</Link>
            </p>
          )}
        </form>
      )}
      <ErrorText text={error} />
      {done && (
        <p role="status" className="good">
          {done}
        </p>
      )}
    </section>
  );
}

export function Services({
  data,
  onChanged,
}: {
  data: Connections;
  onChanged: () => Promise<void>;
}) {
  return (
    <>
      <p className="notice" lang="te">
        {t.order}
      </p>
      <p className="who">
        {data.can_edit ? `${t.safe} ${t.newOnly}` : t.onlyOwner}
      </p>
      {GROUPS.map((group) => (
        <div key={group.title}>
          <h2>{group.title}</h2>
          <div className="columns">
            {group.services.map((name) => {
              const connection = data.services.find((s) => s.service === name);
              return (
                connection && (
                  <Card key={name} connection={connection} data={data} onChanged={onChanged} />
                )
              );
            })}
          </div>
        </div>
      ))}
    </>
  );
}
