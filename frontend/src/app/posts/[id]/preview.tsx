import { useState } from "react";

import { Icon } from "@/components/icons";
import { Tabs } from "@/components/ui";
import type { Post, PostContent } from "@/lib/api";
import { mediaUrl } from "@/lib/format";
import { m } from "@/lib/messages";

const t = m.posts;

function Files({ post }: { post: Post }) {
  if (post.media.length === 0) {
    return (
      <div className="not-made">
        <Icon name={post.format === "short_video" ? "play" : "content"} size={34} />
        {t.noPicture}
      </div>
    );
  }
  return (
    <div className="frame">
      {post.media.map((f, i) =>
        f.kind === "video" ? (
          <video
            key={f.id}
            controls
            playsInline
            preload="metadata"
            poster={f.cover_id ? mediaUrl(f.cover_id) : undefined}
            src={mediaUrl(f.id)}
          />
        ) : (
          // The files are private and already the right size.
          // eslint-disable-next-line @next/next/no-img-element
          <img key={f.id} src={mediaUrl(f.id)} alt={post.content?.slides[i]?.heading ?? ""} />
        ),
      )}
    </div>
  );
}

/** The post as people will see it, one platform at a time. */
export function Preview({ post }: { post: Post }) {
  const [platform, setPlatform] = useState("");
  const shown = post.platform_posts.find((p) => p.platform === platform) ?? post.platform_posts[0];
  if (!shown) return null;
  const name = shown.account ?? post.brand;
  return (
    <section className="panel spaced">
      <Tabs
        label={t.platformsLabel}
        current={shown.platform}
        onChange={setPlatform}
        tabs={post.platform_posts.map((p) => ({
          key: p.platform,
          label: m.integrations[p.platform] ?? p.platform,
        }))}
      />
      {post.media_report?.is_mock && <p className="notice">{t.mockMedia}</p>}
      <div className="preview-stage">
        <article className="phone">
          <div className="phone-head">
            <span className="mark">{name.slice(0, 1)}</span>
            <span>
              <strong>{name}</strong>
              {shown.ai_generated && <small>{t.aiLabel}</small>}
            </span>
          </div>
          <Files post={post} />
          <div className="phone-body">
            {shown.title && (
              <p lang={post.language}>
                <strong>{shown.title}</strong>
              </p>
            )}
            <p className="caption" lang={post.language}>
              {shown.text}
            </p>
            {shown.tags.length > 0 && (
              <small>
                {t.tags}: {shown.tags.join(", ")}
              </small>
            )}
          </div>
        </article>
      </div>
      {post.media.length > 1 && <small>{t.slideHint}</small>}
      {post.credits.length > 0 && (
        <small>
          {t.credits}{" "}
          {post.credits.map((c) => (
            <a key={c.page} href={c.page} target="_blank" rel="noreferrer">
              {c.author} ({c.site}){" "}
            </a>
          ))}
        </small>
      )}
    </section>
  );
}

export function Script({ content, language }: { content: PostContent; language: string }) {
  return (
    <section className="panel spaced">
      <h2>{content.scenes.length > 0 ? t.scenes : t.slides}</h2>
      {content.scenes.map((s, i) => (
        <div key={i} className="part">
          <h3>
            {t.scene} {i + 1} · {s.seconds} {t.seconds}
          </h3>
          <p>
            <small>{t.voice}</small>
            <span lang={language}>{s.voiceover}</span>
          </p>
          <p>
            <small>{t.onScreen}</small>
            <span lang={language}>{s.on_screen_text}</span>
          </p>
          <p>
            <small>{t.visual}</small>
            {s.visual}
          </p>
        </div>
      ))}
      {content.slides.map((s, i) => (
        <div key={i} className="part">
          <h3 lang={language}>
            {content.slides.length > 1 && `${i + 1}. `}
            {s.heading}
          </h3>
          <p lang={language}>{s.text}</p>
          <small>
            {t.visual}: {s.visual}
          </small>
        </div>
      ))}
    </section>
  );
}
