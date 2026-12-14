import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable } from "@/components/bits";
import { api, tickerHref, type LabPage } from "@/lib/api";
import { utc } from "@/lib/format";

export default function Page({ params }: PageProps<"/labs/[key]">) {
  return <Suspense fallback={<div className="skeleton" />}><Lab params={params} /></Suspense>;
}

async function Lab({ params }: { params: PageProps<"/labs/[key]">["params"] }) {
  await connection();
  const { key } = await params;
  const d = await api<LabPage>(`/labs/${encodeURIComponent(key)}`);
  if (!d) notFound();
  const ranked = [...d.models].sort((a, b) => (b.score ?? -9) - (a.score ?? -9)).slice(0, 15);
  return (
    <>
      <section className="page-hero">
        <p className="muted small"><Link href="/labs">Companies</Link> / {d.name}</p>
        <h1>{d.name}</h1>
        <p className="lede">{d.models.length} models tracked. The timeline shows new models we first saw and the company&rsquo;s official posts.</p>
      </section>
      <div className="main2">
        <BoardTable title={`${d.name} models by momentum`} tickers={ranked} asOf={null} empty="No scored models yet." />
        <section className="panel" data-testid="timeline">
          <header className="panel-h"><h2>Timeline</h2></header>
          <ol className="timeline">
            {d.timeline.map((e, i) => (
              <li key={i} className={`tl-${e.kind}`}>
                <span className="dot" aria-hidden />
                <time dateTime={e.when}>{utc(e.when).slice(0, 10)}</time>
                {e.ticker_id ? <Link href={tickerHref(e.ticker_id)}>{e.title}</Link> : <a href={e.url} target="_blank" rel="noreferrer">{e.title}</a>}
                <span className="tl-kind">{e.kind === "model" ? "model" : "announcement"}</span>
              </li>
            ))}
          </ol>
        </section>
      </div>
    </>
  );
}
