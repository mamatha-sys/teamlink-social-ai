"use client";

import { type FormEvent, useState } from "react";

import { Shell } from "@/components/shell";
import { api, ApiError } from "@/lib/api";
import { errorText, m } from "@/lib/messages";

function PasswordForm() {
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const element = event.currentTarget;
    const form = new FormData(element);
    if (form.get("next") !== form.get("repeat")) {
      setMessage({ ok: false, text: m.password.mismatch });
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      await api("POST", "/auth/change-password", {
        current_password: form.get("current"),
        new_password: form.get("next"),
      });
      element.reset();
      setMessage({ ok: true, text: m.password.done });
    } catch (e) {
      setMessage({ ok: false, text: errorText(e instanceof ApiError ? e.code : "unknown") });
    }
    setBusy(false);
  }

  return (
    <form method="post" className="panel narrow" onSubmit={submit}>
      <h1>{m.password.title}</h1>
      <label>
        {m.password.current}
        <input name="current" type="password" autoComplete="current-password" required />
      </label>
      <label>
        {m.password.next}
        <input name="next" type="password" autoComplete="new-password" minLength={12} required />
      </label>
      <label>
        {m.password.repeat}
        <input name="repeat" type="password" autoComplete="new-password" minLength={12} required />
      </label>
      {message && (
        <p role={message.ok ? "status" : "alert"} className={message.ok ? "good" : "bad"}>
          {message.text}
        </p>
      )}
      <button disabled={busy}>{m.password.submit}</button>
    </form>
  );
}

export default function SettingsPage() {
  return (
    <Shell>
      <PasswordForm />
    </Shell>
  );
}
