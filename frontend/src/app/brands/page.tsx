"use client";

import Link from "next/link";

import { ErrorText, Shell, useCan } from "@/components/shell";
import type { BrandSummary } from "@/lib/api";
import { m } from "@/lib/messages";
import { useLoaded } from "@/lib/use-loaded";

function Brands() {
  const { data, error } = useLoaded<BrandSummary[]>("/brands");
  const canEdit = useCan("brand.edit");
  return (
    <>
      <div className="title-row">
        <h1>{m.brands.title}</h1>
        {canEdit && (
          <Link className="button" href="/brands/new">
            {m.brands.add}
          </Link>
        )}
      </div>
      <ErrorText text={error} />
      {data?.length === 0 && <p>{m.brands.empty}</p>}
      {data && data.length > 0 && (
        <ul className="rows panel">
          {data.map((b) => (
            <li key={b.id}>
              <Link href={`/brands/${b.id}`}>{b.name}</Link>
              <span>{[b.industry, b.city].filter(Boolean).join(", ")}</span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

export default function BrandsPage() {
  return (
    <Shell>
      <Brands />
    </Shell>
  );
}
