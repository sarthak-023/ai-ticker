import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable } from "@/components/bits";
import { TapeFeed } from "@/components/Tape";
import { api, type Board, type Sector, type TapeEvent } from "@/lib/api";
import { SECTOR_LABEL, signed } from "@/lib/format";

export default function Home({ searchParams }: PageProps<"/">) {
  return (
    <>
      <div className="hero">
        <div>
          <h1>What&rsquo;s moving in AI right now</h1>
          <p className="lede">
            Models, tools, open-source repos and papers from Hugging Face, GitHub, Hacker News, arXiv, AI lab blogs and
            OpenRouter, priced by how fast they are gaining real traction, compared with others in the same field.
          </p>
        </div>
      </div>
      <Suspense fallback={<p className="muted">Loading the market…</p>}>
        <Market searchParams={searchParams} />
      </Suspense>
    </>
  );
}

function heatColor(ch: number | null, score: number | null) {
  const v = ch ?? score ?? 0;
  const a = Math.min(Math.abs(v) / 1.2, 1) * 0.35 + 0.05;
  return v >= 0 ? `rgba(46,230,166,${a})` : `rgba(255,92,122,${a})`;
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
    api<{ events: TapeEvent[] }>(`/tape?limit=40${sector ? `&sector=${sector}` : ""}`),
  ]);
  if (!sectors || !top) return <p className="panel pad">The market data service is not reachable right now. Try again in a minute.</p>;
  return (
    <div className="grid">
      <section className="panel span12" aria-label="Sectors">
        <header className="panel-h">
          <h2>Sectors {sector ? `· ${SECTOR_LABEL[sector] ?? sector}` : ""}</h2>
          {sector ? <Link href="/" className="small">show all</Link> : <span className="src">avg momentum · 24h change</span>}
        </header>
        <div className="heat" data-testid="heatmap">
          {sectors.sectors.map((s) => (
            <Link key={s.sector} href={`/?sector=${s.sector}`} className="tile" style={{ background: heatColor(s.avg_ch24, s.avg_score) }}
              aria-current={s.sector === sector ? "true" : undefined}>
              <span className="tn">{SECTOR_LABEL[s.sector] ?? s.sector}</span>
              <span className="tv">{s.tickers} tickers</span>
              <span className="tv">24h {signed(s.avg_ch24)}</span>
            </Link>
          ))}
        </div>
      </section>
      <div className="span4"><BoardTable title="Top momentum" tickers={top.tickers} asOf={top.as_of} empty="No scores yet." /></div>
      <div className="span4"><BoardTable title="Top gainers (24h)" tickers={gainers?.tickers ?? []} asOf={gainers?.as_of ?? null}
        empty="Gainers appear once a ticker has a score from 24 hours ago." /></div>
      <div className="span4"><BoardTable title="New listings (7d)" tickers={fresh?.tickers ?? []} asOf={fresh?.as_of ?? null}
        empty="No new listings this week." hint="First time in its sector's top 10." /></div>
      <div className="span8"><TapeFeed initial={tape?.events ?? []} /></div>
      <div className="span4"><BoardTable title="Most talked about (48h)" tickers={talked?.tickers ?? []} asOf={talked?.as_of ?? null}
        empty="No mentions on Hacker News or Reddit in the last 48 hours." /></div>
    </div>
  );
}
