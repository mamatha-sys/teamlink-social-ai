"use client";

import { type FormEvent, useState } from "react";

import { lines, str, TextArea, TextField } from "@/components/fields";
import { ErrorText, useFailure } from "@/components/shell";
import { api, ApiError, type Post, type PostContent } from "@/lib/api";
import { m } from "@/lib/messages";

const t = m.posts;

/** A person's own words. Scenes, slides and platforms keep their number and order. */
export function EditForm({
  post,
  content,
  onDone,
  onCancel,
}: {
  post: Post;
  content: PostContent;
  onDone: () => void;
  onCancel: () => void;
}) {
  const failure = useFailure();
  const [error, setError] = useState("");
  const [problems, setProblems] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const changed: PostContent = {
      scenes: content.scenes.map((_, i) => ({
        seconds: Number(str(form, `seconds-${i}`)),
        voiceover: str(form, `voiceover-${i}`),
        on_screen_text: str(form, `screen-${i}`),
        visual: str(form, `visual-${i}`),
      })),
      slides: content.slides.map((_, i) => ({
        heading: str(form, `heading-${i}`),
        text: str(form, `text-${i}`),
        visual: str(form, `visual-${i}`),
      })),
      posts: content.posts.map(({ platform }) => ({
        platform,
        title: str(form, `title-${platform}`),
        caption: str(form, `caption-${platform}`),
        hashtags: str(form, `hashtags-${platform}`).split(/\s+/).filter(Boolean),
        tags: lines(form, `tags-${platform}`),
      })),
    };
    setBusy(true);
    setError("");
    setProblems([]);
    try {
      await api("PUT", `/posts/${post.id}/content`, {
        script_id: post.script_id,
        content: changed,
      });
      onDone();
    } catch (e) {
      setError(failure(e));
      if (e instanceof ApiError) setProblems(e.problems);
      setBusy(false);
    }
  }

  return (
    <form method="post" className="panel spaced" onSubmit={save}>
      <h2>{t.edit}</h2>
      <p>{t.editHint}</p>
      {content.scenes.map((s, i) => (
        <fieldset key={i} className="part">
          <legend>
            {t.scene} {i + 1}
          </legend>
          <TextArea label={t.voice} name={`voiceover-${i}`} defaultValue={s.voiceover} maxLength={800} />
          <TextField label={t.onScreen} name={`screen-${i}`} defaultValue={s.on_screen_text} maxLength={120} />
          <TextArea label={t.visual} name={`visual-${i}`} defaultValue={s.visual} maxLength={800} rows={2} />
          <TextField
            label={t.secondsField}
            name={`seconds-${i}`}
            type="number"
            min={2}
            max={20}
            defaultValue={s.seconds}
            required
          />
        </fieldset>
      ))}
      {content.slides.map((s, i) => (
        <fieldset key={i} className="part">
          <legend>
            {t.slide} {i + 1}
          </legend>
          <TextField label={t.headingField} name={`heading-${i}`} defaultValue={s.heading} maxLength={120} required />
          <TextArea label={t.textField} name={`text-${i}`} defaultValue={s.text} maxLength={800} />
          <TextArea label={t.visual} name={`visual-${i}`} defaultValue={s.visual} maxLength={800} rows={2} />
        </fieldset>
      ))}
      {content.posts.map((p) => (
        <fieldset key={p.platform} className="part">
          <legend>{m.integrations[p.platform] ?? p.platform}</legend>
          {p.platform === "youtube" && (
            <TextField label={t.titleField} name="title-youtube" defaultValue={p.title} maxLength={100} required />
          )}
          <TextArea
            label={t.captionField}
            name={`caption-${p.platform}`}
            defaultValue={p.caption}
            maxLength={5000}
            rows={6}
            required
          />
          <TextField label={t.hashtagsField} name={`hashtags-${p.platform}`} defaultValue={p.hashtags.join(" ")} />
          {p.platform === "youtube" && (
            <TextArea label={t.tagsField} name="tags-youtube" defaultValue={p.tags.join("\n")} rows={4} />
          )}
        </fieldset>
      ))}
      <ErrorText text={error} />
      {problems.length > 0 && (
        <>
          <p>{t.fixThese}</p>
          <ul>
            {problems.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ul>
        </>
      )}
      <div className="actions">
        <button disabled={busy}>{busy ? m.common.saving : t.editSave}</button>
        <button type="button" className="quiet" onClick={onCancel}>
          {m.common.cancel}
        </button>
      </div>
    </form>
  );
}
