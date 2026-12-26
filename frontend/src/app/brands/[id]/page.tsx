"use client";

import { useParams, useRouter } from "next/navigation";
import { type FormEvent, useState } from "react";

import { Checks, LANGUAGES, lines, str, TextArea, TextField } from "@/components/fields";
import { Icon } from "@/components/icons";
import { ErrorText, useCan, useFailure } from "@/components/shell";
import { PageHead } from "@/components/ui";
import { api, type Brand, type BrandKit } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const EMPTY: BrandKit = {
  name: "",
  industry: "",
  city: "",
  languages: ["te", "en"],
  is_sensitive: false,
  description: "",
  audience: "",
  tone: "",
  call_to_action: "",
  website: "",
  phone: "",
  voice: "female",
  colours: [],
  do: [],
  dont: [],
  banned_phrases: [],
};

function Colours({ start }: { start: string[] }) {
  const [colours, setColours] = useState(start.map((value, key) => ({ key, value })));
  const [next, setNext] = useState(start.length);
  const t = m.brands;
  return (
    <fieldset>
      <legend>{t.colours}</legend>
      <small>{t.coloursHint}</small>
      <div className="colours">
        {colours.map(({ key, value }, i) => (
          <span key={key}>
            <input
              type="color"
              name="colours"
              defaultValue={value}
              aria-label={`${t.colours} ${i + 1}`}
            />
            <button
              type="button"
              className="plain-button"
              aria-label={t.removeColour}
              onClick={() => setColours(colours.filter((c) => c.key !== key))}
            >
              <Icon name="close" size={16} />
            </button>
          </span>
        ))}
        {colours.length < 5 && (
          <button
            type="button"
            className="quiet small"
            onClick={() => {
              setColours([...colours, { key: next, value: "#1a5fd0" }]);
              setNext(next + 1);
            }}
          >
            {t.addColour}
          </button>
        )}
      </div>
    </fieldset>
  );
}

function KitForm({ brand }: { brand: Brand | null }) {
  const router = useRouter();
  const failure = useFailure();
  const canEdit = useCan("brand.edit");
  const [version, setVersion] = useState(brand?.version);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const kit = brand?.kit ?? EMPTY;
  const t = m.brands;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body: BrandKit = {
      name: str(form, "name"),
      industry: str(form, "industry"),
      city: str(form, "city"),
      languages: form.getAll("languages").map(String),
      is_sensitive: form.has("is_sensitive"),
      description: str(form, "description"),
      audience: str(form, "audience"),
      tone: str(form, "tone"),
      call_to_action: str(form, "call_to_action"),
      website: str(form, "website"),
      phone: str(form, "phone"),
      voice: str(form, "voice"),
      colours: form.getAll("colours").map(String),
      do: lines(form, "do"),
      dont: lines(form, "dont"),
      banned_phrases: lines(form, "banned_phrases"),
    };
    setBusy(true);
    setSaved(false);
    setError("");
    try {
      if (brand) {
        const result = await api<Brand>("PUT", `/brands/${brand.id}`, body);
        setVersion(result.version);
        setSaved(true);
      } else {
        await api<Brand>("POST", "/brands", body);
        router.push("/brands");
      }
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }

  return (
    <form method="post" onSubmit={submit}>
      <PageHead
        title={brand ? kit.name : t.newTitle}
        text={version && `${t.version} ${version}`}
        back={{ href: "/brands", label: t.back }}
      />
      <fieldset disabled={!canEdit} className="plain">
        <div className="columns">
          <section className="panel">
            <h2>{t.basics}</h2>
            <TextField label={t.name} name="name" defaultValue={kit.name} maxLength={120} required />
            <TextField label={t.industry} name="industry" defaultValue={kit.industry} />
            <TextField label={t.city} name="city" defaultValue={kit.city} />
            <Checks
              label={t.languages}
              name="languages"
              options={LANGUAGES}
              chosen={kit.languages}
            />
            <TextArea
              label={t.description}
              name="description"
              defaultValue={kit.description}
              maxLength={2000}
            />
            <TextArea
              label={t.audience}
              name="audience"
              defaultValue={kit.audience}
              maxLength={1000}
            />
            <TextField label={t.website} name="website" defaultValue={kit.website} />
            <TextField label={t.phone} name="phone" defaultValue={kit.phone} />
            <label className="check">
              <input type="checkbox" name="is_sensitive" defaultChecked={kit.is_sensitive} />
              <span>
                {t.sensitive}
                <small>{t.sensitiveHint}</small>
              </span>
            </label>
          </section>
          <section className="panel">
            <h2>{t.voice}</h2>
            <TextArea
              label={t.tone}
              hint={t.toneHint}
              name="tone"
              defaultValue={kit.tone}
              maxLength={500}
            />
            <TextField
              label={t.callToAction}
              hint={t.callToActionHint}
              name="call_to_action"
              defaultValue={kit.call_to_action}
            />
            <label>
              {t.speaker}
              <select name="voice" defaultValue={kit.voice}>
                {Object.entries(t.speakers).map(([value, text]) => (
                  <option key={value} value={value}>
                    {text}
                  </option>
                ))}
              </select>
            </label>
            <TextArea
              label={t.do}
              hint={m.common.onePerLine}
              name="do"
              defaultValue={kit.do.join("\n")}
            />
            <TextArea
              label={t.dont}
              hint={m.common.onePerLine}
              name="dont"
              defaultValue={kit.dont.join("\n")}
            />
            <TextArea
              label={t.banned}
              hint={m.common.onePerLine}
              name="banned_phrases"
              defaultValue={kit.banned_phrases.join("\n")}
            />
          </section>
          <section className="panel">
            <h2>{t.look}</h2>
            <Colours start={kit.colours} />
          </section>
        </div>
        <ErrorText text={error} />
        {saved && (
          <p role="status" className="good">
            {m.common.saved}
          </p>
        )}
        {canEdit && <button disabled={busy}>{busy ? m.common.saving : m.common.save}</button>}
      </fieldset>
    </form>
  );
}

function LogoForm({ brand }: { brand: Brand }) {
  const failure = useFailure();
  const canEdit = useCan("brand.edit");
  const [logo, setLogo] = useState(brand.logo_id);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const t = m.brands;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const file = new FormData(event.currentTarget).get("logo");
    if (!(file instanceof File) || file.size === 0) return;
    setBusy(true);
    setError("");
    try {
      setLogo((await api<Brand>("PUT", `/brands/${brand.id}/logo`, file)).logo_id);
    } catch (e) {
      setError(failure(e));
    }
    setBusy(false);
  }

  return (
    <form method="post" onSubmit={submit} className="panel spaced">
      <h2>{t.logo}</h2>
      {logo ? (
        // The file is private and small.
        // eslint-disable-next-line @next/next/no-img-element
        <img className="logo" src={`/api/v1/media/${logo}`} alt={brand.kit.name} />
      ) : (
        <p>{t.logoNone}</p>
      )}
      <ErrorText text={error} />
      {canEdit && (
        <>
          <TextField
            label={t.logo}
            hint={t.logoHint}
            name="logo"
            type="file"
            accept="image/png,image/jpeg,image/webp"
            required
          />
          <button disabled={busy}>{busy ? m.common.saving : t.logoSend}</button>
        </>
      )}
    </form>
  );
}

function ExistingBrand({ id }: { id: string }) {
  const { data, error } = useLoaded<Brand>(`/brands/${id}`);
  if (error) return <ErrorText text={error} />;
  return data ? (
    <>
      <KitForm brand={data} />
      <LogoForm brand={data} />
    </>
  ) : (
    <p>{m.common.loading}</p>
  );
}

export default function BrandPage() {
  const { id } = useParams<{ id: string }>();
  return <>{id === "new" ? <KitForm brand={null} /> : <ExistingBrand id={id} />}</>;
}
