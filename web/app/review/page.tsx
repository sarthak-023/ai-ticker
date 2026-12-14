import { connection } from "next/server";
import { Suspense } from "react";
import { api } from "@/lib/api";

export default function Review() {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">For maintainers</p>
        <h1>Names waiting for review</h1>
        <p className="lede">Model names from benchmark sources that we could not match to a ticker. Nothing is guessed: these scores stay off the site until a person links them.</p>
      </section>
      <Suspense fallback={<div className="skeleton" />}><List /></Suspense>
    </>
  );
}

async function List() {
  await connection();
  const d = await api<{ unmatched: { alias: string; source: string }[] }>("/review/aliases");
  const rows = d?.unmatched ?? [];
  return (
    <section className="panel cmp" data-testid="review">
      <header className="panel-h"><h2>{rows.length} unmatched names</h2></header>
      <table><thead><tr><th>Name</th><th>Source</th></tr></thead>
        <tbody>{rows.slice(0, 300).map((r) => <tr key={r.source + r.alias}><td>{r.alias}</td><td className="muted">{r.source}</td></tr>)}</tbody></table>
    </section>
  );
}
