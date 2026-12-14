import { Layers, LayoutGrid, Radio, Zap } from "lucide-react";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable, Tip } from "@/components/bits";
import BoardTabs from "@/components/BoardTabs";
import Explainer from "@/components/Explainer";
import { CountUp, Reveal } from "@/components/fx";
import { SectorIcon } from "@/components/icons";
import { TapeFeed } from "@/components/Tape";
import { api, type Board, type Sector, type TapeEvent } from "@/lib/api";
import { SECTOR_LABEL, signed } from "@/lib/format";

export default function Home({ searchParams }: PageProps<"/">) {
  return (
    <Suspense fallback={<div className="skeleton" aria-label="Loading the market" />}>
      <Market searchParams={searchParams} />
    </Suspense>
  );
}

async function Market({ searchParams }: { searchParams: PageProps<"/">["searchParams"] }) {
  await connection();
  const sp = await searchParams;
  const sector = typeof sp.sector === "string" ? sp.sector : undefined;
  const q = sector ? `?sector=${encodeURIComponent(sector)}&limit=12` : "?limit=12";
  const [sectors, top, gainers, fresh, talked, tape] = await Promise.all([
    api<{ sectors: Sector[] }>("/sectors"),
    api<Board>(`/boards/top${q}`),
    api<Board>(`/boards/gainers${q}`),
    api<Board>(`/boards/new${q}`),
    api<Board>(`/boards/talked${q}`),
    api<{ events: TapeEvent[] }>(`/tape?limit=60${sector ? `&sector=${sector}` : ""}`),
  ]);
  if (!sectors || !top) return <p className="panel pad">The market data service is not reachable right now. Please try again in a minute.</p>;
  const total = sectors.sectors.reduce((a, s) => a + s.tickers, 0);
  const biggest = Math.max(...sectors.sectors.map((s) => s.tickers));
  const boards = [
    { key: "top", label: "Top momentum", b: top, empty: "No scores yet.", tip: "The items gaining attention fastest right now, compared with others in the same field." },
    { key: "gainers", label: "Biggest gainers", b: gainers, empty: "Available after 24 hours of data: gainers compare today's momentum with yesterday's.", tip: "Largest rise in momentum over the last 24 hours." },
    { key: "new", label: "New listings", b: fresh, empty: "No new entries into a field's top 10 in the last 7 days.", tip: "First time an item entered the top 10 of its field, like an IPO." },
    { key: "talked", label: "Most discussed", b: talked, empty: "No Hacker News or Reddit discussion in the last 48 hours.", tip: "Most discussion threads on Hacker News and Reddit in the last 48 hours." },
  ];
  return (
    <>
      <section className="hero2">
        <Reveal className="hero-copy">
          <p className="eyebrow"><span className="pulse" aria-hidden /> Live · refreshed every 10 minutes</p>
          <h1>The live market for <span className="grad">AI</span></h1>
          <p className="lede">Track new AI models, tools, open-source projects and research in one place, ranked by real traction
            from Hugging Face, GitHub, Hacker News, arXiv, AI lab blogs and OpenRouter.</p>
          <div className="cta">
            <Link href="/discover" className="btn primary">Find AI for a task</Link>
            <Link href="/compare" className="btn">Compare models</Link>
            <Link href="/digest/today" className="btn">Today&rsquo;s summary</Link>
          </div>
        </Reveal>
        <Reveal className="summary" delay={0.08}>
          <div><Layers size={18} aria-hidden /><CountUp value={total} /><span>AI items tracked</span><small>models, tools, repos, datasets, papers</small></div>
          <div><LayoutGrid size={18} aria-hidden /><CountUp value={sectors.sectors.length} /><span>fields</span><small>language, image, video, audio, code…</small></div>
          <div><Radio size={18} aria-hidden /><CountUp value={6} /><span>live sources</span><small>checked every 10 minutes</small></div>
          <div><Zap size={18} aria-hidden /><CountUp value={tape?.events.length ?? 0} /><span>latest events</span><small>releases, trends, papers, buzz</small></div>
        </Reveal>
      </section>

      <Explainer />

      <section className="fields" aria-label="Fields">
        <div className="sec-h">
          <h2>Browse by field<Tip text="Select a field to filter the leaderboard and the live feed. The bar shows how many items each field has." /></h2>
          {sector ? <Link href="/" className="small">Clear filter ✕</Link> : null}
        </div>
        <div className="heat" data-testid="heatmap">
          {sectors.sectors.map((s, i) => (
            <Link key={s.sector} href={s.sector === sector ? "/" : `/?sector=${s.sector}`} className={`tile ${s.sector === sector ? "on" : ""}`}
              aria-current={s.sector === sector ? "true" : undefined} style={{ "--i": i } as React.CSSProperties}>
              <span className="tn"><SectorIcon sector={s.sector} size={16} />{SECTOR_LABEL[s.sector] ?? s.sector}</span>
              <span className="tv"><b>{s.tickers.toLocaleString("en")}</b> items{s.avg_ch24 != null ? ` · 24h ${signed(s.avg_ch24)}` : ""}</span>
              <span className="tbar" aria-hidden><i style={{ width: `${(s.tickers / biggest) * 100}%` }} /></span>
            </Link>
          ))}
        </div>
      </section>

      <div className="main2">
        <Reveal className="panel">
          <BoardTabs tabs={boards.map((x) => ({ key: x.key, label: x.label, count: x.b?.tickers.length ?? 0 }))}>
            {boards.map((x) => (
              <BoardTable key={x.key} bare kind={x.key} title={x.label} tickers={x.b?.tickers ?? []} asOf={x.b?.as_of ?? null} empty={x.empty} tip={x.tip} />
            ))}
          </BoardTabs>
        </Reveal>
        <Reveal delay={0.06}><TapeFeed initial={tape?.events ?? []} /></Reveal>
      </div>
    </>
  );
}
