import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { T } from "@/components/I18n";
import { api, type Lab } from "@/lib/api";
import { ago } from "@/lib/format";

export const metadata = { title: "AI labs and companies", description: "Every model and announcement from each AI company on one timeline." };

export default function LabsPage() {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow"><T k="labs.eyebrow" /></p>
        <h1><T k="labs.title" /></h1>
        <p className="lede"><T k="labs.lede" /></p>
      </section>
      <Suspense fallback={<div className="skeleton" />}><Index /></Suspense>
    </>
  );
}

async function Index() {
  await connection();
  const d = await api<{ labs: Lab[] }>("/labs");
  const labs = d?.labs ?? [];
  return (
    <div className="cards labs" data-testid="labs">
      {labs.map((l) => (
        <Link key={l.key} href={`/labs/${l.key}`} className="ccard lab">
          <span className="avatar" aria-hidden>{l.name.slice(0, 1)}</span>
          <b>{l.name}</b>
          <span className="muted small">{l.models} model{l.models === 1 ? "" : "s"} · latest {ago(l.latest)}</span>
        </Link>
      ))}
    </div>
  );
}
