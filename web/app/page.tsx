import { Layers, LayoutGrid, Radio, Zap } from "lucide-react";
import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable, Tip } from "@/components/bits";
import BoardTabs from "@/components/BoardTabs";
import Explainer from "@/components/Explainer";
import { CountUp, Reveal } from "@/components/fx";
import { T } from "@/components/I18n";
import type { Key } from "@/lib/i18n-dict";
import { SectorIcon } from "@/components/icons";
import { TapeFeed } from "@/components/Tape";
import LiveChart from "@/components/LiveChart";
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
  const [sectors, top, gainers, fresh, talked, tape, chart] = await Promise.all([
    api<{ sectors: Sector[] }>("/sectors"),
    api<Board>(`/boards/top${q}`),
    api<Board>(`/boards/gainers${q}`),
    api<Board>(`/boards/new${q}`),
    api<Board>(`/boards/talked${q}`),
    api<{ events: TapeEvent[] }>(`/tape?limit=60${sector ? `&sector=${sector}` : ""}`),
    api<Parameters<typeof LiveChart>[0]["initial"]>(`/chart/top?n=8&hours=48${sector ? `&sector=${sector}` : ""}`),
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
          <p className="eyebrow"><span className="pulse" aria-hidden /> <T k="hero.live" /></p>
          <h1><T k="hero.title" /> <span className="grad">AI</span></h1>
          <p className="lede"><T k="hero.lede" /></p>
          <div className="cta">
            <Link href="/discover" className="btn primary"><T k="btn.find" /></Link>
            <Link href="/compare" className="btn"><T k="btn.compare" /></Link>
            <Link href="/digest/today" className="btn"><T k="btn.today" /></Link>
          </div>
        </Reveal>
        <Reveal className="summary" delay={0.08}>
          <div><Layers size={18} aria-hidden /><CountUp value={total} /><span><T k="sum.items" /></span><small><T k="sum.items.sub" /></small></div>
          <div><LayoutGrid size={18} aria-hidden /><CountUp value={sectors.sectors.length} /><span><T k="sum.fields" /></span><small><T k="sum.fields.sub" /></small></div>
          <div><Radio size={18} aria-hidden /><CountUp value={6} /><span><T k="sum.sources" /></span><small><T k="sum.sources.sub" /></small></div>
          <div><Zap size={18} aria-hidden /><CountUp value={tape?.events.length ?? 0} /><span><T k="sum.events" /></span><small><T k="sum.events.sub" /></small></div>
        </Reveal>
      </section>

      <Explainer />

      <section className="fields" aria-label="Fields">
        <div className="sec-h">
          <h2><T k="fields.title" /><Tip text="Select a field to filter the leaderboard and the live feed. The bar shows how many items each field has." /></h2>
          {sector ? <Link href="/" className="small"><T k="fields.clear" /> ✕</Link> : null}
        </div>
        <div className="heat" data-testid="heatmap">
          {sectors.sectors.map((s, i) => (
            <Link key={s.sector} href={s.sector === sector ? "/" : `/?sector=${s.sector}`} className={`tile ${s.sector === sector ? "on" : ""}`}
              aria-current={s.sector === sector ? "true" : undefined} style={{ "--i": i } as React.CSSProperties}>
              <span className="tn"><SectorIcon sector={s.sector} size={16} /><T k={`sector.${s.sector}` as Key} /></span>
              <span className="tv"><b>{s.tickers.toLocaleString("en")}</b> items{s.avg_ch24 != null ? ` · 24h ${signed(s.avg_ch24)}` : ""}</span>
              <span className="tbar" aria-hidden><i style={{ width: `${(s.tickers / biggest) * 100}%` }} /></span>
            </Link>
          ))}
        </div>
      </section>

      <Reveal className="chart-wrap"><LiveChart initial={chart} sector={sector} /></Reveal>

      <div className="main2">
        <Reveal className="panel">
          <BoardTabs tabs={boards.map((x) => ({ key: x.key, label: x.label, tkey: `tab.${x.key}`, count: x.b?.tickers.length ?? 0 }))}>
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
