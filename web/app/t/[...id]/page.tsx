import Link from "next/link";
import { notFound } from "next/navigation";
import { connection } from "next/server";
import { Suspense } from "react";
import { Change, SectorChip, Sparkline, Src } from "@/components/bits";
import WatchStar from "@/components/WatchStar";
import { HypeBadge } from "@/components/Badges";
import CopyCode from "@/components/CopyCode";
import Oneliner from "@/components/Oneliner";
import Votes from "@/components/Votes";
import { api, tickerHref, type CompareData, type TickerDetail, type TryIt } from "@/lib/api";
import { ago, compact, fmt, METRIC_LABEL, SECTOR_LABEL, SOURCE_LABEL, symbol, utc } from "@/lib/format";

export async function generateMetadata({ params }: PageProps<"/t/[...id]">): Promise<import("next").Metadata> {
  const id = (await params).id.map(decodeURIComponent).join("/");
  const d = await api<TickerDetail>(`/tickers/${id}`);
  if (!d) return { title: "Not found" };
  const name = d.ticker.name.includes(": ") ? d.ticker.name.split(": ").slice(1).join(": ") : d.ticker.name;
  const description = d.ticker.oneliner || `${name}: momentum, benchmarks and how to try it, with sources.`;
  const image = `/og/ticker?id=${encodeURIComponent(id)}`;
  return { title: name, description, openGraph: { title: name, description, images: [image] }, twitter: { card: "summary_large_image", images: [image] } };
}

export default function TickerPage({ params }: PageProps<"/t/[...id]">) {
  return (
    <Suspense fallback={<p className="muted">Loading…</p>}>
      <Detail params={params} />
    </Suspense>
  );
}

const SHOWN = ["score", "stars", "downloads", "likes", "hn_points", "reddit_score", "upvotes", "trending_score", "price_in", "price_out"];

async function Detail({ params }: { params: PageProps<"/t/[...id]">["params"] }) {
  await connection();
  const id = (await params).id.map(decodeURIComponent).join("/");
  const d = await api<TickerDetail>(`/tickers/${id}`);
  if (!d) notFound();
  const t = d.ticker;
  const peers = (await api<{ peers: { id: string; distance: number }[] }>(`/tickers/${id}/peers?n=5`))?.peers ?? [];
  const strip = peers.length && t.kind === "model" ? await api<CompareData>(`/compare?ids=${[id, ...peers.map((p) => p.id)].map(encodeURIComponent).join(",")}`) : null;
  const metrics = SHOWN.filter((m) => d.series[m]);
  const tryit = await api<TryIt>(`/tickers/${id}/tryit`);
  return (
    <>
      <div className="hero">
        <div>
          <p className="muted small"><Link href="/">Market</Link> / <Link href={`/?sector=${t.sector}`}>{SECTOR_LABEL[t.sector] ?? t.sector}</Link></p>
          <h1>{t.name.includes(": ") ? t.name.split(": ").slice(1).join(": ") : t.name} <WatchStar id={t.id} /></h1>
          <p className="badges"><HypeBadge hype={t.hype} why={t.hype_why} />{t.hype_why ? <span className="muted small">{t.hype_why}</span> : null}<Votes id={t.id} /></p>
          <p className="muted"><span className="src">{symbol(t.name)}</span> · <SectorChip sector={t.sector} /> · {t.kind}{t.is_open === true ? " · open" : t.is_open === false ? " · closed" : ""}{t.licence ? ` · ${t.licence}` : ""}</p>
          <p className="lede" data-testid="oneliner">{t.oneliner ? <Oneliner id={t.id} text={t.oneliner} /> : "No description yet."}</p>
          <div className="links">
            {Object.entries(t.urls).map(([k, u]) => <a key={k} href={u} target="_blank" rel="noreferrer">{SOURCE_LABEL[k] ?? k} ↗</a>)}
            {t.kind === "model" ? <Link href={`/compare?ids=${[id, ...peers.slice(0, 3).map((p) => p.id)].map(encodeURIComponent).join(",")}`}>Compare with peers →</Link> : null}
          </div>
        </div>
      </div>
      <div className="grid">
        {tryit ? <TryPanel t={tryit} /> : null}
        <section className="panel span12" aria-label="Numbers">
          <header className="panel-h"><h2>Numbers</h2><span className="src">first seen {ago(t.first_seen)}</span></header>
          <div className="kv" data-testid="numbers">
            <div>
              <span className="k">Momentum</span>
              <span className="v">{t.score == null ? "—" : t.score.toFixed(2)}</span>
              {t.score == null ? <span className="muted small">Not scored: no public traction signals (stars, downloads, mentions) yet.</span> : null}
              <span>24h <Change value={t.ch24} /> · 7d <Change value={t.ch7} /></span>
              <Src source="ai-ticker" ts={d.series.score?.points.at(-1)?.[0]} label="momentum" />
            </div>
            {metrics.filter((m) => m !== "score").map((m) => {
              const s = d.series[m];
              const last = s.points.at(-1)!;
              return (
                <div key={m} data-metric={m}>
                  <span className="k">{METRIC_LABEL[m] ?? m}</span>
                  <span className="v">{m.startsWith("price") ? `$${last[1]}` : compact(last[1])}</span>
                  <Sparkline points={s.points} lowerIsBetter={m.startsWith("price") || m === "trend_rank"} />
                  <Src source={s.source} ts={last[0]} />
                </div>
              );
            })}
          </div>
        </section>
        {strip && strip.groups.length ? <PeerStrip data={strip} self={id} /> : null}
        <section className="panel span12">
          <header className="panel-h"><h2>Events</h2><span className="src">{d.events.length} shown</span></header>
          <ol className="events" style={{ listStyle: "none", margin: 0, padding: 0 }}>
            {d.events.length ? d.events.map((e) => (
              <li key={e.id} className={`ev t-${e.type}`}>
                <span className="etype">{e.type.toUpperCase()}</span>
                <span className="etitle"><a href={e.url} target="_blank" rel="noreferrer">{e.title}</a></span>
                <span className="src" title={utc(e.ts)}>{SOURCE_LABEL[e.source] ?? e.source} · {ago(e.ts)}</span>
              </li>
            )) : <li className="muted pad">No events yet.</li>}
          </ol>
        </section>
      </div>
    </>
  );
}

/** The few benchmarks most models in the strip share, with the best value marked. */
function PeerStrip({ data, self }: { data: CompareData; self: string }) {
  const KEY = ["AA Intelligence Index", "Arena Text", "GPQA Diamond", "SWE-bench Verified", "Arena WebDev", "Price · input ($ per M tokens)"];
  const all = data.groups.flatMap((g) => g.rows).filter((r) => r.independent && r.cells[self]);
  const rank = (r: CompareData["groups"][0]["rows"][0]) => { const i = KEY.indexOf(r.benchmark); return i < 0 ? 100 - r.coverage / 10 : i; };
  const rows = all.sort((a, b) => rank(a) - rank(b)).slice(0, 4);
  return (
    <section className="panel span12 cmp" data-testid="peers">
      <header className="panel-h"><h2>Vs similar models</h2><Link href={`/compare?ids=${data.models.map((m) => encodeURIComponent(m.id)).join(",")}`} className="small">full comparison →</Link></header>
      <table>
        <thead><tr><th>Model</th>{rows.map((r) => <th key={r.benchmark} className="r">{r.benchmark}</th>)}</tr></thead>
        <tbody>
          {data.models.map((m) => (
            <tr key={m.id}>
              <td className="tk"><Link href={tickerHref(m.id)} className="sym">{symbol(m.name)}</Link>{m.id === self ? <span className="chip">this</span> : null}</td>
              {rows.map((r) => {
                const c = r.cells[m.id];
                return <td key={r.benchmark} className={`cell ${r.best.includes(m.id) ? "best" : ""}`}>
                  {c ? <><span className="num">{r.unit === "$" ? `$${c.score}` : fmt(c.score)}</span> <Src source={c.source} ts={c.date} /></> : <span className="nr">not reported</span>}
                </td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

const VERDICT: Record<string, string> = { yes: "Yes", no: "No", conditions: "With conditions", check: "Check first", api: "Via API" };

function TryPanel({ t }: { t: TryIt }) {
  return (
    <section className="panel span12 tryit" data-testid="tryit">
      <header className="panel-h"><h2>How to try it</h2></header>
      <div className="try-grid">
        <div className="try-facts">
          <div className="fact"><span className="k">Cost</span><p data-testid="cost">{t.cost}</p></div>
          <div className="fact"><span className="k">Can I use it for business?</span>
            <p><span className={`verdict v-${t.licence.verdict}`} data-testid="licence">{VERDICT[t.licence.verdict]}</span> {t.licence.text}</p></div>
          {t.links.length ? (
            <div className="fact"><span className="k">Open</span>
              <ul className="trylinks">{t.links.map((l) => <li key={l.url}><a href={l.url} target="_blank" rel="noreferrer">{l.label} ↗</a></li>)}</ul></div>
          ) : null}
        </div>
        <div className="try-cmds">
          {t.commands.length ? t.commands.map((c) => <CopyCode key={c.label} label={c.label} code={c.code} />)
            : <p className="muted">No command needed: open the links on the left.</p>}
        </div>
      </div>
    </section>
  );
}
