"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { str, TextArea } from "@/components/fields";
import { ErrorText, useFailure } from "@/components/shell";
import { Empty, PageHead } from "@/components/ui";
import { api, type BrandSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.campaigns;

function NewCampaign() {
  const router = useRouter();
  const failure = useFailure();
  const { data: brands, error: loadError } = useLoaded<BrandSummary[]>("/brands");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [example, setExample] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError("");
    try {
      const made = await api<{ id: string }>("POST", "/campaigns", {
        brand_id: str(form, "brand"),
        brief: str(form, "brief"),
      });
      router.push(`/campaigns/${made.id}`);
    } catch (e) {
      setError(failure(e));
      setBusy(false);
    }
  }

  if (!brands) return loadError ? <ErrorText text={loadError} /> : <p>{m.common.loading}</p>;
  if (brands.length === 0) {
    return (
      <Empty icon="brands" title={m.brands.empty} text={t.needBrand}>
        <Link className="button" href="/brands/new">
          {m.brands.add}
        </Link>
      </Empty>
    );
  }
  return (
    <div className="wide-left">
      <form method="post" className="panel" onSubmit={submit}>
        <label>
          {t.brand}
          <select name="brand" required>
            {brands.map((b) => (
              <option key={b.id} value={b.id}>
                {b.name}
              </option>
            ))}
          </select>
        </label>
        <TextArea
          key={example}
          label={t.brief}
          hint={t.briefHint}
          name="brief"
          rows={6}
          defaultValue={example}
          minLength={10}
          maxLength={2000}
          required
        />
        <small>{t.examplesTitle}</small>
        <div className="examples">
          {t.examples.map(([name, text]) => (
            <button key={name} type="button" className="quiet small" onClick={() => setExample(text)}>
              {name}
            </button>
          ))}
        </div>
        <ErrorText text={error} />
        <button disabled={busy}>{t.start}</button>
      </form>
      <section className="panel">
        <h2>{t.what}</h2>
        <ol className="plain start">
          {t.next.map((text, i) => (
            <li key={text}>
              <span className="dot">{i + 1}</span>
              <span>{text}</span>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
}

export default function NewCampaignPage() {
  return (
    <>
      <PageHead title={t.add} back={{ href: "/campaigns", label: t.back }} />
      <NewCampaign />
    </>
  );
}
