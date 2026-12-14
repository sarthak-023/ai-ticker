import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import Subscribe from "@/components/Subscribe";
import { api, PUBLIC_API, tickerHref, type Digest } from "@/lib/api";

export const metadata = { title: "The week in AI", description: "The week's biggest moves in AI, with sources. Free weekly newsletter." };

export default function Page({ params }: PageProps<"/weekly/[week]">) {
  return <Suspense fallback={<div className="skeleton" />}><Week params={params} /></Suspense>;
}

async function Week({ params }: { params: PageProps<"/weekly/[week]">["params"] }) {
  await connection();
  const { week } = await params;
  const d = await api<Omit<Digest, "date"> & { week: string }>(`/weekly/${encodeURIComponent(week)}`);
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">Weekly newsletter</p>
        <h1>The week in AI{d ? ` · ${d.week}` : ""}</h1>
        <p className="lede">{d ? d.text : "The first weekly summary is written at the end of the week."} One email a week, free, unsubscribe any time.</p>
        <Subscribe />
      </section>
      {d ? (
        <section className="panel">
          <header className="panel-h"><h2>Top {d.items.length} of the week</h2><a href={`${PUBLIC_API}/weekly.rss`} className="small">RSS</a></header>
          <ol className="rlist" data-testid="weekly">
            {d.items.map((it, i) => (
              <li key={i}><span className="rn">{i + 1}</span>
                <div className="rbody">{it.ticker_id ? <Link href={tickerHref(it.ticker_id)} className="rname">{it.title}</Link> : it.url ? <a href={it.url} className="rname" target="_blank" rel="noreferrer">{it.title}</a> : <span className="rname">{it.title}</span>}
                  <p className="reason">{it.detail}</p></div><span /></li>
            ))}
          </ol>
        </section>
      ) : null}
    </>
  );
}
