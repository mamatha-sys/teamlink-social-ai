"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  createContext,
  type ReactNode,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";

import { Icon, type IconName } from "@/components/icons";
import { Logo } from "@/components/logo";
import { api, ApiError, type Integration, type Me } from "@/lib/api";
import { errorText, m } from "@/lib/messages";

const MeContext = createContext<Me | null>(null);
const IntegrationsContext = createContext<Integration[]>([]);

export function useMe(): Me | null {
  return useContext(MeContext);
}

export function useIntegrations(): Integration[] {
  return useContext(IntegrationsContext);
}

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

type Module = { href: string; label: string; icon: IconName };

const GROUPS: { title: string; modules: Module[] }[] = [
  { title: "", modules: [{ href: "/", label: m.nav.dashboard, icon: "home" }] },
  {
    title: m.nav.create,
    modules: [
      { href: "/campaigns", label: m.nav.campaigns, icon: "campaign" },
      { href: "/posts", label: m.nav.content, icon: "content" },
      { href: "/calendar", label: m.nav.calendar, icon: "calendar" },
    ],
  },
  {
    title: m.nav.publish,
    modules: [
      { href: "/approvals", label: m.nav.approvals, icon: "approve" },
      { href: "/schedule", label: m.nav.schedule, icon: "schedule" },
      { href: "/accounts", label: m.nav.accounts, icon: "accounts" },
    ],
  },
  {
    title: m.nav.measure,
    modules: [
      { href: "/results", label: m.nav.results, icon: "results" },
      { href: "/costs", label: m.nav.costs, icon: "costs" },
    ],
  },
  {
    title: m.nav.setUp,
    modules: [
      { href: "/brands", label: m.nav.brands, icon: "brands" },
      { href: "/system", label: m.nav.system, icon: "system" },
      { href: "/settings", label: m.nav.settings, icon: "person" },
    ],
  },
];

function Menu({ waiting, path }: { waiting: number; path: string }) {
  return (
    <nav aria-label={m.nav.menu}>
      {GROUPS.map((group) => (
        <div key={group.title} className="nav-group">
          {group.title && <p>{group.title}</p>}
          {group.modules.map(({ href, label, icon }) => {
            const here = href === "/" ? path === "/" : path === href || path.startsWith(`${href}/`);
            return (
              <Link key={href} href={href} aria-current={here ? "page" : undefined}>
                <Icon name={icon} />
                {label}
                {href === "/approvals" && waiting > 0 && <span className="count">{waiting}</span>}
              </Link>
            );
          })}
        </div>
      ))}
    </nav>
  );
}

/** Frame for every signed-in page. It always says when connections are mocks. */
function Shell({ children }: { children: ReactNode }) {
  const router = useRouter();
  const path = usePathname();
  const failure = useFailure();
  const [me, setMe] = useState<Me | null>(null);
  const [integrations, setIntegrations] = useState<Integration[]>([]);
  const [waiting, setWaiting] = useState(0);
  const [openedAt, setOpenedAt] = useState<string | null>(null);
  const [error, setError] = useState("");
  // Going to another page closes the menu on a phone.
  const open = openedAt === path;

  useEffect(() => {
    async function load() {
      try {
        const loaded = await api<Me>("GET", "/auth/me");
        setIntegrations(await api<Integration[]>("GET", "/system/integrations"));
        setMe(loaded);
      } catch (e) {
        setError(failure(e));
      }
    }
    void load();
    window.addEventListener("connections-changed", load);
    return () => window.removeEventListener("connections-changed", load);
  }, [failure]);

  const signedIn = me !== null;
  useEffect(() => {
    if (!signedIn) return;
    const ask = () =>
      api<number>("GET", "/posts/waiting-count").then(setWaiting, () => {
        // The number is only a hint. The page itself reports what fails.
      });
    void ask();
    const timer = setInterval(() => void ask(), 20_000);
    return () => clearInterval(timer);
  }, [signedIn, path]);

  async function logout() {
    try {
      await api("POST", "/auth/logout");
      router.replace("/login");
    } catch (e) {
      setError(failure(e));
    }
  }

  if (!me) {
    return <main className="lone">{error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>}</main>;
  }
  const mocks = integrations.filter((i) => i.is_mock);
  return (
    <MeContext value={me}>
      <IntegrationsContext value={integrations}>
        <a className="skip" href="#content">
          {m.nav.skip}
        </a>
        <div className="app">
          <header className="phone-bar">
            <button
              className="plain-button"
              aria-expanded={open}
              aria-controls="menu"
              onClick={() => setOpenedAt(open ? null : path)}
            >
              <Icon name={open ? "close" : "menu"} />
              {m.nav.menu}
            </button>
            <Logo />
          </header>
          <aside
            id="menu"
            className={open ? "side open" : "side"}
            onClick={(e) => {
              if (e.target instanceof Element && e.target.closest("a")) setOpenedAt(null);
            }}
          >
            <div className="side-name">
              <Logo />
              <small>{m.nav.product}</small>
            </div>
            {me.permissions.includes("campaign.create") && (
              <Link className="button side-new" href="/campaigns/new">
                <Icon name="plus" />
                {m.campaigns.add}
              </Link>
            )}
            <Menu waiting={waiting} path={path} />
            <div className="side-person">
              <span>
                {me.full_name}
                <small>
                  {me.email} · {me.role}
                </small>
              </span>
              <button className="plain-button" onClick={() => void logout()}>
                <Icon name="logout" size={18} />
                {m.nav.logout}
              </button>
            </div>
          </aside>
          <main id="content">
            {mocks.length > 0 && (
              <div className="mock-banner" role="status">
                <strong>{m.home.mockMode}</strong> {m.home.mockText}{" "}
                <Link href="/system">
                  {m.home.mockSee} ({mocks.length})
                </Link>
              </div>
            )}
            <ErrorText text={error} />
            {children}
          </main>
        </div>
      </IntegrationsContext>
    </MeContext>
  );
}

/** One frame for the whole app, so the menu stays in place from page to page. */
export function Frame({ children }: { children: ReactNode }) {
  return usePathname() === "/login" ? children : <Shell>{children}</Shell>;
}
