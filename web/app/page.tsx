import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable, Tip } from "@/components/bits";
import Explainer from "@/components/Explainer";
import { CountUp, Reveal, Spotlight } from "@/components/fx";
import { SectorIcon } from "@/components/icons";
import { TapeFeed } from "@/components/Tape";
import { api, type Board, type Sector, type TapeEvent } from "@/lib/api";
import { SECTOR_LABEL, signed } from "@/lib/format";

export default function Home({ searchParams }: PageProps<"/">) {
  return (
    <>
      <Reveal className="hero">
        <div>
          <p className="eyebrow"><span className="pulse" aria-hidden /> Live · updated every 10 minutes</p>
          <h1>What&rsquo;s moving in <span className="grad">AI</span> right now</h1>
          <p className="lede">
            One screen for new models, tools, open-source repos and papers from Hugging Face, GitHub, Hacker News, arXiv,
            AI lab blogs and OpenRouter, ranked by how fast each is gaining real traction in its own field.
          </p>
        </div>
      </Reveal>
      <Explainer />
      <Suspense fallback={<div className="skeleton" aria-label="Loading the market" />}>
        <Market searchParams={searchParams} />
      </Suspense>
    </>
  );
}

async function Market({ searchParams }: { searchParams: PageProps<"/">["searchParams"] }) {
  await connection();
  const sp = await searchParams;
  const sector = typeof sp.sector === "string" ? sp.sector : undefined;
  const q = sector ? `?sector=${encodeURIComponent(sector)}&limit=10` : "?limit=10";
  const [sectors, top, gainers, fresh, talked, tape] = await Promise.all([
    api<{ sectors: Sector[] }>("/sectors"),
    api<Board>(`/boards/top${q}`),
    api<Board>(`/boards/gainers${q}`),
    api<Board>(`/boards/new${q}`),
    api<Board>(`/boards/talked${q}`),
    api<{ events: TapeEvent[] }>(`/tape?limit=60${sector ? `&sector=${sector}` : ""}`),
  ]);
  if (!sectors || !top) return <p className="panel pad">The market data service is not reachable right now. Try again in a minute.</p>;
  const total = sectors.sectors.reduce((a, s) => a + s.tickers, 0);
  const biggest = Math.max(...sectors.sectors.map((s) => s.tickers));
  return (
    <div className="grid">
      <Reveal className="span12 stats">
        <div className="stat"><CountUp value={total} /><span>things tracked</span></div>
        <div className="stat"><CountUp value={sectors.sectors.length} /><span>fields</span></div>
        <div className="stat"><CountUp value={6} /><span>live sources</span></div>
        <div className="stat"><CountUp value={tape?.events.length ?? 0} /><span>latest events</span></div>
      </Reveal>
      <Reveal className="span12">
        <Spotlight className="panel" aria-label="Sectors">
          <header className="panel-h">
            <h2>Fields{sector ? ` · ${SECTOR_LABEL[sector] ?? sector}` : ""}<Tip text="Tap a field to see only its boards and tape. Colour shows the average 24-hour change: cyan is heating up, rose is cooling." /></h2>
            {sector ? <Link href="/" className="small pill">✕ show all fields</Link> : <span className="src">tap to filter</span>}
          </header>
          <div className="heat" data-testid="heatmap">
            {sectors.sectors.map((s, i) => {
              const v = s.avg_ch24 ?? 0;
              return (
                <Link key={s.sector} href={`/?sector=${s.sector}`} className={`tile ${s.sector === sector ? "on" : ""} ${v > 0 ? "hot" : v < 0 ? "cold" : ""}`}
                  aria-current={s.sector === sector ? "true" : undefined} style={{ "--i": i } as React.CSSProperties}>
                  <span className="tn"><SectorIcon sector={s.sector} size={16} />{SECTOR_LABEL[s.sector] ?? s.sector}</span>
                  <span className="tv"><b>{s.tickers}</b> tracked · 24h {signed(s.avg_ch24)}</span>
                  <span className="tbar" aria-hidden><i style={{ width: `${(s.tickers / biggest) * 100}%` }} /></span>
                </Link>
              );
            })}
          </div>
        </Spotlight>
      </Reveal>
      <Reveal className="span4" delay={0.05}><BoardTable kind="top" title="Top momentum" tickers={top.tickers} asOf={top.as_of} empty="No scores yet."
        tip="The hottest items right now, by momentum: how fast they gain stars, downloads, likes and mentions versus their field." /></Reveal>
      <Reveal className="span4" delay={0.1}><BoardTable kind="gainers" title="Top gainers (24h)" tickers={gainers?.tickers ?? []} asOf={gainers?.as_of ?? null}
        empty="Gainers appear once an item has a score from 24 hours ago. Check back tomorrow." tip="Biggest rise in momentum since yesterday." /></Reveal>
      <Reveal className="span4" delay={0.15}><BoardTable kind="new" title="New listings (7d)" tickers={fresh?.tickers ?? []} asOf={fresh?.as_of ?? null}
        empty="No new listings this week yet." tip="First time an item broke into the top 10 of its field, like an IPO." /></Reveal>
      <Reveal className="span8"><TapeFeed initial={tape?.events ?? []} /></Reveal>
      <Reveal className="span4" delay={0.05}><BoardTable kind="talked" title="Most talked about (48h)" tickers={talked?.tickers ?? []} asOf={talked?.as_of ?? null}
        empty="No mentions on Hacker News or Reddit in the last 48 hours." tip="Most discussion threads on Hacker News and Reddit in the last two days." /></Reveal>
    </div>
  );
}
