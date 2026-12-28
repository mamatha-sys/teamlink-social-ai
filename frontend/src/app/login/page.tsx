"use client";

import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { Logo } from "@/components/logo";
import { api, ApiError } from "@/lib/api";
import { errorText, m } from "@/lib/messages";

export default function LoginPage() {
  const router = useRouter();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      await api("POST", "/auth/login", {
        email: form.get("email"),
        password: form.get("password"),
      });
      router.replace("/");
    } catch (e) {
      setError(errorText(e instanceof ApiError ? e.code : "unknown"));
      setBusy(false);
    }
  }

  return (
    <div className="door">
      <div className="door-side">
        <Logo />
        <h1>{m.appName}</h1>
        <p>{m.door}</p>
      </div>
      <main>
        <form method="post" className="panel" onSubmit={submit}>
          <h2>{m.login.title}</h2>
          <label>
            {m.login.email}
            <input name="email" type="email" autoComplete="username" required />
          </label>
          <label>
            {m.login.password}
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          {error && (
            <p role="alert" className="bad">
              {error}
            </p>
          )}
          <button disabled={busy}>{busy ? m.login.submitting : m.login.submit}</button>
        </form>
      </main>
    </div>
  );
}
