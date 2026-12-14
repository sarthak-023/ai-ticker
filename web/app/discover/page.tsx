import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { HypeBadge } from "@/components/Badges";
import Finder from "@/components/Finder";
import { T } from "@/components/I18n";
import { SectorIcon } from "@/components/icons";
import { api, tickerHref, type Collection, type FindResult, type Listed } from "@/lib/api";
import { SECTOR_LABEL } from "@/lib/format";

export const metadata = { title: "Find AI for a task", description: "Describe what you want to do and get a ranked shortlist of AI models and tools, with reasons." };

export default function Discover({ searchParams }: PageProps<"/discover">) {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow"><T k="disc.eyebrow" /></p>
        <h1><T k="disc.title" /></h1>
        <p className="lede"><T k="disc.lede" /></p>
      </section>
      <Suspense fallback={<div className="skeleton" />}><Body searchParams={searchParams} /></Suspense>
    </>
  );
}

const ORDER = ["best-for-coding", "runs-on-a-laptop", "free-for-commercial-use", "cheapest-per-token", "best-open-model", "new-this-week"];

async function Body({ searchParams }: { searchParams: PageProps<"/discover">["searchParams"] }) {
  await connection();
  const sp = await searchParams;
  const q = typeof sp.q === "string" ? sp.q : "";
  const c = typeof sp.c === "string" ? sp.c : "";
  const [found, col, cols] = await Promise.all([
    q ? api<FindResult>(`/find?q=${encodeURIComponent(q)}`) : null,
    c ? api<Collection>(`/collections/${c}?limit=20`) : null,
    Promise.all(ORDER.map((k) => api<Collection>(`/collections/${k}?limit=3`))),
  ]);
  return (
    <>
      <Finder initial={q} />
      {found ? (
        <section className="panel results" data-testid="results">
          <header className="panel-h"><h2>Results for &ldquo;{found.query}&rdquo;</h2>
            <span className="understood">We understood: {found.understood.sector ? <b>{SECTOR_LABEL[found.understood.sector]}</b> : "any field"}
              {found.understood.collection_title ? <> · <b>{found.understood.collection_title}</b></> : null}</span></header>
          {found.note ? <p className="hint">{found.note}</p> : null}
          <List items={found.items} empty="Nothing matched yet. Try other words, or browse a list below." />
        </section>
      ) : null}
      {col ? (
        <section className="panel results" data-testid="collection">
          <header className="panel-h"><h2>{col.title}</h2><Link href="/discover" className="small">All lists</Link></header>
          <p className="hint">{col.description}</p>
          <List items={col.items} empty="No items in this list yet." />
        </section>
      ) : null}
      <h2 className="sec-title"><T k="disc.lists" /></h2>
      <div className="cards" data-testid="collections">
        {cols.filter(Boolean).map((x) => (
          <Link key={x!.key} href={`/discover?c=${x!.key}`} className="ccard">
            <b>{x!.title}</b>
            <span className="muted small">{x!.description}</span>
            <ol>{x!.items.slice(0, 3).map((i) => <li key={i.ticker.id}>{i.ticker.name.split(": ").pop()}</li>)}</ol>
            <span className="more">See the list →</span>
          </Link>
        ))}
      </div>
    </>
  );
}

function List({ items, empty }: { items: Listed[]; empty: string }) {
  if (!items.length) return <p className="empty">{empty}</p>;
  return (
    <ol className="rlist">
      {items.map((i, n) => (
        <li key={i.ticker.id}>
          <span className="rn">{n + 1}</span>
          <div className="rbody">
            <div className="symline"><Link href={tickerHref(i.ticker.id)} className="rname">{i.ticker.name.split(": ").pop()}</Link><HypeBadge hype={i.ticker.hype} why={i.ticker.hype_why} /></div>
            {i.ticker.oneliner ? <p className="muted small">{i.ticker.oneliner}</p> : null}
            <p className="reason">{i.reason}</p>
          </div>
          <span className="field"><SectorIcon sector={i.ticker.sector} size={13} /> {SECTOR_LABEL[i.ticker.sector] ?? i.ticker.sector}</span>
        </li>
      ))}
    </ol>
  );
}
