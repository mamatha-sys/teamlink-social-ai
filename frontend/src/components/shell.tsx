"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type ReactNode, useCallback, useEffect, useState } from "react";

import { api, ApiError, type Me, type SystemStatus } from "@/lib/api";
import { errorText, m } from "@/lib/messages";

type Loaded = { me: Me; status: SystemStatus };

/** Frame for every signed-in page. It always shows which connections are mocks. */
export function Shell({
  children,
}: {
  children: (status: SystemStatus, recheck: () => Promise<void>) => ReactNode;
}) {
  const router = useRouter();
  const [loaded, setLoaded] = useState<Loaded | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const me = await api<Me>("GET", "/auth/me");
      const status = await api<SystemStatus>("GET", "/system/status");
      setLoaded({ me, status });
      setError("");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace("/login");
      else setError(errorText(e instanceof ApiError ? e.code : "unknown"));
    }
  }, [router]);

  useEffect(() => {
    // The state is set after the requests finish, not while the effect runs.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load();
  }, [load]);

  async function logout() {
    try {
      await api("POST", "/auth/logout");
      router.replace("/login");
    } catch (e) {
      if (e instanceof ApiError && e.status === 401) router.replace("/login");
      else setError(errorText(e instanceof ApiError ? e.code : "unknown"));
    }
  }

  const mocks = loaded?.status.integrations.filter((i) => i.is_mock) ?? [];
  return (
    <>
      {mocks.length > 0 && (
        <div className="mock-banner" role="status">
          <strong>{m.mockBanner}</strong>{" "}
          {mocks.map((i) => m.integrations[i.key] ?? i.key).join(", ")}
        </div>
      )}
      {loaded && (
        <header className="topbar">
          <strong>{loaded.me.organization}</strong>
          <Link href="/">{m.nav.home}</Link>
          <Link href="/settings">{m.nav.settings}</Link>
          <span className="who">
            {loaded.me.email} ({loaded.me.role})
          </span>
          <button className="quiet" onClick={logout}>
            {m.nav.logout}
          </button>
        </header>
      )}
      <main>
        {error && (
          <p role="alert" className="bad">
            {error}
          </p>
        )}
        {loaded ? children(loaded.status, load) : !error && <p>{m.home.checking}</p>}
      </main>
    </>
  );
}
