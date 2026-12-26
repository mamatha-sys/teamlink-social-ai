import Link from "next/link";
import type { ReactNode } from "react";

import { Icon, type IconName } from "@/components/icons";
import { m } from "@/lib/messages";

export type Tone = "plain" | "info" | "wait" | "good" | "bad";

/** The state of something, in words and in colour. */
export function Pill({ tone = "plain", children }: { tone?: Tone; children: ReactNode }) {
  return <span className={`pill ${tone}`}>{children}</span>;
}

export function PageHead({
  title,
  lang,
  text,
  back,
  children,
}: {
  title: string;
  lang?: string;
  text?: ReactNode;
  back?: { href: string; label: string };
  children?: ReactNode;
}) {
  return (
    <div className="page-head">
      <div>
        {back && (
          <Link href={back.href} className="back">
            <Icon name="left" size={16} />
            {back.label}
          </Link>
        )}
        <h1 lang={lang}>{title}</h1>
        {text && <div className="lead">{text}</div>}
      </div>
      {children && <div className="actions">{children}</div>}
    </div>
  );
}

/** What a page shows before there is anything on it: why, and what to do. */
export function Empty({
  icon,
  title,
  text,
  children,
}: {
  icon: IconName;
  title: string;
  text?: string;
  children?: ReactNode;
}) {
  return (
    <section className="panel empty">
      <span className="empty-icon">
        <Icon name={icon} size={26} />
      </span>
      <h2>{title}</h2>
      {text && <p>{text}</p>}
      {children}
    </section>
  );
}

export function Platforms({ names }: { names: string[] }) {
  return (
    <span className="platforms">
      {names.map((name) => (
        <span key={name} className={`platform ${name}`}>
          {m.integrations[name] ?? name}
        </span>
      ))}
    </span>
  );
}

export type Tab<K extends string> = { key: K; label: string; count?: number };

export function Tabs<K extends string>({
  label,
  tabs,
  current,
  onChange,
}: {
  label: string;
  tabs: Tab<K>[];
  current: K;
  onChange: (key: K) => void;
}) {
  return (
    <div className="tabs" role="group" aria-label={label}>
      {tabs.map((t) => (
        <button
          key={t.key}
          type="button"
          aria-pressed={t.key === current}
          onClick={() => onChange(t.key)}
        >
          {t.label}
          {t.count !== undefined && <span className="tab-count">{t.count}</span>}
        </button>
      ))}
    </div>
  );
}

/** Where something stands on its way. Steps before `at` are done. */
export function Steps({ names, at }: { names: string[]; at: number }) {
  return (
    <ol className="steps">
      {names.map((name, i) => (
        <li
          key={name}
          className={i < at ? "done" : i === at ? "now" : undefined}
          aria-current={i === at ? "step" : undefined}
        >
          <span className="dot">{i < at ? <Icon name="check" size={14} /> : i + 1}</span>
          {name}
        </li>
      ))}
    </ol>
  );
}
