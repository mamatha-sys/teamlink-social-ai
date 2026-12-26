"use client";

import Link from "next/link";
import { useState } from "react";

import { PostCard } from "@/components/post-row";
import { ErrorText } from "@/components/shell";
import { Empty, PageHead, Tabs } from "@/components/ui";
import type { PostSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.library;
type Group = "making" | "waiting" | "ready" | "scheduled" | "published" | "other";
const GROUPS: Group[] = ["making", "waiting", "ready", "scheduled", "published", "other"];
const OF_STATUS: Record<string, Group> = {
  awaiting_approval: "waiting",
  approved: "ready",
  scheduled: "scheduled",
  published: "published",
  rejected: "other",
};

const groupOf = (post: PostSummary): Group =>
  post.error_code ? "other" : (OF_STATUS[post.status] ?? "making");

function Choice({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: string;
  options: [string, string][];
  onChange: (value: string) => void;
}) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        <option value="">{t.any}</option>
        {options.map(([key, text]) => (
          <option key={key} value={key}>
            {text}
          </option>
        ))}
      </select>
    </label>
  );
}

function Library({ posts }: { posts: PostSummary[] }) {
  const [group, setGroup] = useState<Group | "all">("all");
  const [words, setWords] = useState("");
  const [campaign, setCampaign] = useState("");
  const [format, setFormat] = useState("");
  const [platform, setPlatform] = useState("");

  const found = posts.filter(
    (p) =>
      (!campaign || p.campaign_id === campaign) &&
      (!format || p.format === format) &&
      (!platform || p.platforms.includes(platform)) &&
      p.title.toLowerCase().includes(words.trim().toLowerCase()),
  );
  const shown = group === "all" ? found : found.filter((p) => groupOf(p) === group);
  const platforms = ["youtube", "instagram", "facebook"];
  return (
    <>
      <div className="filters">
        <label>
          {t.search}
          <input type="search" value={words} onChange={(e) => setWords(e.target.value)} />
        </label>
        <Choice
          label={t.campaign}
          value={campaign}
          onChange={setCampaign}
          options={[...new Map(posts.map((p) => [p.campaign_id, p.campaign]))]}
        />
        <Choice
          label={t.format}
          value={format}
          onChange={setFormat}
          options={Object.entries(m.campaigns.formats)}
        />
        <Choice
          label={t.platform}
          value={platform}
          onChange={setPlatform}
          options={platforms.map((p) => [p, m.integrations[p]])}
        />
      </div>
      <Tabs
        label={t.title}
        current={group}
        onChange={setGroup}
        tabs={[
          { key: "all" as const, label: t.groups.all, count: found.length },
          ...GROUPS.map((key) => ({
            key,
            label: t.groups[key],
            count: found.filter((p) => groupOf(p) === key).length,
          })),
        ]}
      />
      {shown.length === 0 && <p>{t.none}</p>}
      <div className="cards">
        {shown.map((post) => (
          <PostCard key={post.id} post={post} />
        ))}
      </div>
    </>
  );
}

export default function ContentPage() {
  const { data, error } = useLoaded<PostSummary[]>("/posts", (posts) =>
    posts.some((p) => groupOf(p) === "making"),
  );
  return (
    <>
      <PageHead title={t.title} text={t.intro} />
      <ErrorText text={error} />
      {!data && !error && <p>{m.common.loading}</p>}
      {data?.length === 0 && (
        <Empty icon="content" title={t.empty} text={t.emptyText}>
          <Link className="button" href="/campaigns">
            {m.campaigns.title}
          </Link>
        </Empty>
      )}
      {data && data.length > 0 && <Library posts={data} />}
    </>
  );
}
