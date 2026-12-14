import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { SectorChip, Src } from "@/components/bits";
import { api, PUBLIC_API, tickerHref, type Digest } from "@/lib/api";

export default function DigestPage({ params }: PageProps<"/digest/[day]">) {
  return <Suspense fallback={<p className="muted">Loading…</p>}><Bell params={params} /></Suspense>;
}

async function Bell({ params }: { params: PageProps<"/digest/[day]">["params"] }) {
  await connection();
  const { day } = await params;
  const d = await api<Digest>(`/digest/${encodeURIComponent(day)}`);
  return (
    <>
      <div className="hero">
        <div>
          <h1>Closing bell{d ? ` · ${d.date}` : ""}</h1>
          <p className="lede">The day in AI in one minute: {d ? d.text : "no digest yet for this day."}</p>
          <div className="links"><a href={`${PUBLIC_API}/digest.rss`}>RSS feed</a><Link href="/weekly/latest">This week</Link><Link href={`/digest/${day}/script`}>Video script</Link><Link href="/">Back to the market</Link></div>
        </div>
      </div>
      {d ? (
        <section className="panel">
          <header className="panel-h"><h2>Top {d.items.length} moves</h2><Src source="ai-ticker" ts={d.date} label="closing bell" /></header>
          <ol className="events" data-testid="digest" style={{ margin: 0, padding: 0, listStyle: "none" }}>
            {d.items.map((it, i) => (
              <li key={i} className="ev">
                <span className="etype">#{i + 1} {it.detail.toUpperCase()}</span>
                <span className="etitle">
                  {it.ticker_id ? <Link href={tickerHref(it.ticker_id)}>{it.title}</Link> : it.url ? <a href={it.url} target="_blank" rel="noreferrer">{it.title}</a> : it.title}
                </span>
                {it.sector ? <SectorChip sector={it.sector} /> : <span />}
              </li>
            ))}
          </ol>
        </section>
      ) : null}
    </>
  );
}
