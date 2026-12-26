"use client";

import Link from "next/link";

import { Icon } from "@/components/icons";
import { ErrorText, useCan } from "@/components/shell";
import { Empty, PageHead } from "@/components/ui";
import type { BrandSummary } from "@/lib/api";
import { mediaUrl } from "@/lib/format";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

const t = m.brands;

export default function BrandsPage() {
  const { data, error } = useLoaded<BrandSummary[]>("/brands");
  const canEdit = useCan("brand.edit");
  const add = canEdit && (
    <Link className="button" href="/brands/new">
      <Icon name="plus" size={18} />
      {t.add}
    </Link>
  );
  return (
    <>
      <PageHead title={t.title} text={t.intro}>
        {data && data.length > 0 && add}
      </PageHead>
      <ErrorText text={error} />
      {!data && !error && <p>{m.common.loading}</p>}
      {data?.length === 0 && (
        <Empty icon="brands" title={t.empty} text={t.emptyText}>
          {add}
        </Empty>
      )}
      <div className="cards">
        {data?.map((b) => (
          <Link key={b.id} className="card" href={`/brands/${b.id}`}>
            <span className="card-body">
              {b.logo_id && (
                // The file is private and small.
                // eslint-disable-next-line @next/next/no-img-element
                <img className="brand-logo" src={mediaUrl(b.logo_id)} alt="" />
              )}
              <h3>{b.name}</h3>
              <span className="who">{[b.industry, b.city].filter(Boolean).join(", ")}</span>
              <span className="swatches" aria-hidden="true">
                {b.colours.map((colour) => (
                  <i key={colour} style={{ background: colour }} />
                ))}
              </span>
            </span>
          </Link>
        ))}
      </div>
    </>
  );
}
