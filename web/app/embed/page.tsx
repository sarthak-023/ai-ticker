import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { api, tickerHref, type Board, type TapeEvent } from "@/lib/api";
import { ago, heat } from "@/lib/format";

export const metadata = { title: "ai-ticker widget", robots: { index: false } };
const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "http://127.0.0.1:7111";

/** Compact, iframe-friendly widget: top 5 by momentum + the 5 latest events. Site chrome is hidden on this page. */
export default function Embed() {
  return <div className="embed-root"><Suspense fallback={<p className="muted pad">Loading…</p>}><Widget /></Suspense></div>;
}

async function Widget() {
  await connection();
  const [top, tape] = await Promise.all([api<Board>("/boards/top?limit=5"), api<{ events: TapeEvent[] }>("/tape?limit=5")]);
  return (
    <div className="widget" data-testid="widget">
      <header><a href={SITE} target="_blank" rel="noreferrer" className="logo">ai<span>·</span>ticker</a><span className="pulse" aria-hidden /> live</header>
      <ol className="w-top">
        {(top?.tickers ?? []).map((t, i) => (
          <li key={t.id}><b>{i + 1}</b><a href={SITE + tickerHref(t.id)} target="_blank" rel="noreferrer">{t.name.split(": ").pop()}</a>
            <span className={`heatword ${heat(t.score).cls}`}>{heat(t.score).word}</span></li>
        ))}
      </ol>
      <ul className="w-tape">
        {(tape?.events ?? []).map((e) => <li key={e.id}><a href={e.url || SITE} target="_blank" rel="noreferrer">{e.title}</a><span className="src">{ago(e.ts)}</span></li>)}
      </ul>
      <footer><Link href={SITE} target="_blank">Powered by ai-ticker · sourced AI market data</Link></footer>
    </div>
  );
}
