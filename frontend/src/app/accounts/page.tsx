"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { ErrorText, Shell, useCan, useFailure } from "@/components/shell";
import { api, type Account, type BrandSummary, type Integration } from "@/lib/api";
import { moment } from "@/lib/format";
import { errorText, m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.accounts;
const PLATFORMS = ["youtube", "instagram", "facebook"];

function Choose({ choice, onDone }: { choice: string; onDone: () => void }) {
  const failure = useFailure();
  const { data, error } = useLoaded<{ account_id: string; name: string; handle: string | null }[]>(
    `/accounts/choices/${choice}`,
  );
  const [problem, setProblem] = useState("");

  async function use(accountId: string) {
    setProblem("");
    try {
      await api("POST", `/accounts/choices/${choice}`, { account_id: accountId });
      onDone();
    } catch (e) {
      setProblem(failure(e));
    }
  }

  return (
    <section className="panel spaced">
      <h2>{t.choose}</h2>
      <ErrorText text={error || problem} />
      <ul className="rows">
        {data?.map((c) => (
          <li key={c.account_id}>
            <span>
              {c.name}
              {c.handle && <small>@{c.handle}</small>}
            </span>
            <button className="small" onClick={() => void use(c.account_id)}>
              {t.use}
            </button>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Slot({
  brandId,
  platform,
  account,
  isTest,
  onChanged,
}: {
  brandId: string;
  platform: string;
  account?: Account;
  isTest: boolean;
  onChanged: () => Promise<void>;
}) {
  const failure = useFailure();
  const canConnect = useCan("accounts.connect");
  const canPause = useCan("publish.pause");
  const [sure, setSure] = useState(false);
  const [error, setError] = useState("");

  async function run(work: () => Promise<unknown>) {
    setError("");
    setSure(false);
    try {
      await work();
      await onChanged();
    } catch (e) {
      setError(failure(e));
    }
  }

  async function connect() {
    const { url } = await api<{ url: string | null }>("POST", "/accounts/connect", {
      brand_id: brandId,
      platform,
    });
    if (url) window.location.assign(url);
  }

  return (
    <div className="part">
      <h3>
        {m.integrations[platform]}{" "}
        {account?.is_mock && <span className="tag-mock">{t.test}</span>}
      </h3>
      {account ? (
        <>
          <p>
            {account.name}
            {account.handle && ` (${account.handle})`}
            <small>
              {t.by} {account.connected_by}, {moment(account.connected_at)}
            </small>
          </p>
          <p className={account.status === "connected" && !account.paused ? "good" : "bad"}>
            {account.paused ? t.stopped : t.statuses[account.status]}
          </p>
        </>
      ) : (
        <p className="who">{t.none}</p>
      )}
      <ErrorText text={error} />
      {sure && account ? (
        <div className="actions">
          <span>{t.disconnectSure}</span>
          <button
            className="small danger"
            onClick={() => void run(() => api("DELETE", `/accounts/${account.id}`))}
          >
            {t.disconnectYes}
          </button>
          <button className="quiet small" onClick={() => setSure(false)}>
            {m.common.cancel}
          </button>
        </div>
      ) : (
        <div className="actions">
          {canConnect && (!account || account.status !== "connected") && (
            <button className="small" onClick={() => void run(connect)}>
              {account ? t.reconnect : isTest ? t.connectTest : t.connect}
            </button>
          )}
          {account && canPause && (
            <button
              className="quiet small"
              onClick={() =>
                void run(() =>
                  api("PUT", "/publishing/controls", {
                    paused: !account.paused,
                    account_id: account.id,
                  }),
                )
              }
            >
              {account.paused ? t.start : t.stop}
            </button>
          )}
          {account && canConnect && (
            <button className="quiet small" onClick={() => setSure(true)}>
              {t.disconnect}
            </button>
          )}
        </div>
      )}
    </div>
  );
}

function Accounts() {
  const router = useRouter();
  const query = useSearchParams();
  const brands = useLoaded<BrandSummary[]>("/brands");
  const accounts = useLoaded<Account[]>("/accounts");
  const integrations = useLoaded<Integration[]>("/system/integrations");
  const problem = query.get("problem");
  const choice = query.get("choose");
  const error = brands.error || accounts.error || integrations.error;
  if (!brands.data || !accounts.data || !integrations.data) {
    return error ? <ErrorText text={error} /> : <p>{m.common.loading}</p>;
  }
  return (
    <>
      <p>{t.intro}</p>
      {problem && <ErrorText text={errorText(problem)} />}
      {query.get("connected") && <p className="notice good">{t.connected}</p>}
      {choice && (
        <Choose
          choice={choice}
          onDone={() => {
            router.replace("/accounts?connected=1");
            void accounts.reload();
          }}
        />
      )}
      {brands.data.length === 0 && (
        <p>
          <Link href="/brands/new">{t.needBrand}</Link>
        </p>
      )}
      {brands.data.map((brand) => (
        <section key={brand.id} className="panel spaced">
          <h2>{brand.name}</h2>
          {PLATFORMS.map((platform) => (
            <Slot
              key={platform}
              brandId={brand.id}
              platform={platform}
              account={accounts.data?.find(
                (a) => a.brand_id === brand.id && a.platform === platform,
              )}
              isTest={integrations.data?.find((i) => i.key === platform)?.is_mock ?? false}
              onChanged={accounts.reload}
            />
          ))}
        </section>
      ))}
      <small>{t.remove}</small>
    </>
  );
}

export default function AccountsPage() {
  return (
    <Shell>
      <h1>{t.title}</h1>
      <Suspense>
        <Accounts />
      </Suspense>
    </Shell>
  );
}
