"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { str, TextArea } from "@/components/fields";
import { ErrorText, Shell, useFailure } from "@/components/shell";
import { api, type BrandSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

function NewCampaign() {
  const router = useRouter();
  const failure = useFailure();
  const { data: brands, error: loadError } = useLoaded<BrandSummary[]>("/brands");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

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
      <>
        <h1>{m.campaigns.add}</h1>
        <p>{m.campaigns.needBrand}</p>
        <Link className="button" href="/brands/new">
          {m.brands.add}
        </Link>
      </>
    );
  }
  return (
    <form method="post" className="panel" onSubmit={submit}>
      <h1>{m.campaigns.add}</h1>
      <label>
        {m.campaigns.brand}
        <select name="brand" required>
          {brands.map((b) => (
            <option key={b.id} value={b.id}>
              {b.name}
            </option>
          ))}
        </select>
      </label>
      <TextArea
        label={m.campaigns.brief}
        hint={m.campaigns.briefHint}
        name="brief"
        rows={5}
        minLength={10}
        maxLength={2000}
        required
      />
      <ErrorText text={error} />
      <button disabled={busy}>{m.campaigns.start}</button>
    </form>
  );
}

export default function NewCampaignPage() {
  return (
    <Shell>
      <NewCampaign />
    </Shell>
  );
}
