"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import { api, ApiError, type Integration, type Me } from "@/lib/api";
import { errorText, m } from "@/lib/messages";

const MeContext = createContext<Me | null>(null);

/** Hides what the role cannot do. The server checks every request again. */
export function useCan(permission: string): boolean {
  return useContext(MeContext)?.permissions.includes(permission) ?? false;
}

/** Turns any failure into text, and sends a signed-out person to the login page. */
export function useFailure(): (error: unknown) => string {
  const router = useRouter();
  return useCallback(
    (error) => {
      if (error instanceof ApiError && error.status === 401) router.replace("/login");
      return errorText(error instanceof ApiError ? error.code : "unknown");
    },
    [router],
  );
}

export function ErrorText({ text }: { text: string }) {
  return text ? (
    <p role="alert" className="bad">
      {text}
    </p>
  ) : null;
}

/** Frame for every signed-in page. It always shows which connections are mocks. */
export function Shell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const failure = useFailure();
  const [me, setMe] = useState<Me | null>(null);
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [waiting, setWaiting] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const loaded = await api<Me>("GET", "/auth/me");
        setIntegrations(await api<Integration[]>("GET", "/system/integrations"));
        setMe(loaded);
        setWaiting(await api<number>("GET", "/posts/waiting-count"));
      } catch (e) {
        setError(failure(e));
      }
    }
    void load();
  }, [failure]);

  async function logout() {
    try {
      await api("POST", "/auth/logout");
      router.replace("/login");
    } catch (e) {
      setError(failure(e));
    }
  }

  const mocks = integrations.filter((i) => i.is_mock);
  return (
    <MeContext value={me}>
      {mocks.length > 0 && (
        <div className="mock-banner" role="status">
          <strong>{m.mockBanner}</strong>{" "}
          {mocks.map((i) => m.integrations[i.key] ?? i.key).join(", ")}
        </div>
      )}
      {me && (
        <header className="topbar">
          <strong>{me.organization}</strong>
          <Link href="/">{m.nav.campaigns}</Link>
          <Link href="/approvals">
            {m.nav.approvals}
            {waiting > 0 && <span className="count">{waiting}</span>}
          </Link>
          <Link href="/schedule">{m.nav.schedule}</Link>
          <Link href="/results">{m.nav.results}</Link>
          <Link href="/costs">{m.nav.costs}</Link>
          <Link href="/brands">{m.nav.brands}</Link>
          <Link href="/accounts">{m.nav.accounts}</Link>
          <Link href="/system">{m.nav.system}</Link>
          <Link href="/settings">{m.nav.settings}</Link>
          <span className="who">
            {me.email} ({me.role})
          </span>
          <button className="quiet" onClick={logout}>
            {m.nav.logout}
          </button>
        </header>
      )}
      <main>
        <ErrorText text={error} />
        {me ? children : !error && <p>{m.common.loading}</p>}
      </main>
    </MeContext>
  );
}
