import { connection } from "next/server";
import { Suspense } from "react";
import Race from "@/components/Race";
import { T } from "@/components/I18n";
import { api } from "@/lib/api";
import { SECTOR_LABEL, utc } from "@/lib/format";

export const metadata = { title: "AI trends over time", description: "How each field of AI is heating up or cooling down, and the race for the top 10." };

type Data = { fields: { day: string; sector: string; avg_score: number; items: number }[]; race: { ts: string; top: { id: string; name: string; sector: string; value: number }[] }[]; history_since: string | null };
const COLORS: Record<string, string> = { llm: "#6366f1", image: "#0ea5e9", video: "#a855f7", audio: "#10b981", code: "#f59e0b", agents: "#ef4444",
  robotics: "#14b8a6", datasets: "#64748b", research: "#8b5cf6", tools: "#06b6d4", other: "#94a3b8" };

export default function Trends() {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow"><T k="nav.trends" /></p>
        <h1>Which fields are heating up?</h1>
        <p className="lede">Average momentum per field over time, and the race for the overall top 10. History builds up from our own measurements every 10 minutes.</p>
      </section>
      <Suspense fallback={<div className="skeleton" />}><Body /></Suspense>
    </>
  );
}

async function Body() {
  await connection();
  const d = await api<Data>("/trends");
  if (!d) return <p className="panel pad">Trends are not available right now.</p>;
  const days = [...new Set(d.fields.map((f) => f.day))];
  const bySector: Record<string, Record<string, number>> = {};
  for (const f of d.fields) (bySector[f.sector] ??= {})[f.day] = f.avg_score;
  const vals = d.fields.map((f) => f.avg_score);
  const [lo, hi] = [Math.min(...vals, 0), Math.max(...vals, 0.1)];
  const W = 760, H = 260, P = 30;
  const x = (i: number) => (days.length < 2 ? W / 2 : P + (i / (days.length - 1)) * (W - 2 * P));
  const y = (v: number) => H - P - ((v - lo) / (hi - lo || 1)) * (H - 2 * P);
  const latest = days.at(-1);
  const ranked = Object.entries(bySector).sort((a, b) => (b[1][latest!] ?? -9) - (a[1][latest!] ?? -9));
  return (
    <div className="main2">
      <section className="panel" data-testid="fields-chart">
        <header className="panel-h"><h2>Momentum by field</h2><span className="src">since {utc(d.history_since).slice(0, 10)}</span></header>
        {days.length < 2 ? (
          <>
            <p className="hint">Only one day of history so far, so here is today&rsquo;s average momentum per field. Lines over time appear from the second day.</p>
            <ul className="fieldbars">
              {ranked.map(([sec, series]) => {
                const v = series[latest!] ?? 0;
                const span = Math.max(...ranked.map(([, s2]) => Math.abs(s2[latest!] ?? 0)), 0.01);
                return <li key={sec} data-series={sec}><span>{SECTOR_LABEL[sec] ?? sec}</span>
                  <span className="fb"><i style={{ width: `${Math.max(2, (Math.abs(v) / span) * 100)}%`, background: COLORS[sec] ?? "#94a3b8" }} /></span>
                  <b className={`num ${v > 0 ? "up" : v < 0 ? "down" : "flat"}`}>{v > 0 ? "+" : ""}{v.toFixed(2)}</b></li>;
              })}
            </ul>
          </>
        ) : null}
        {days.length >= 2 ? <svg viewBox={`0 0 ${W} ${H}`} className="chart" role="img" aria-label="Average momentum per field over time">
          <line x1={P} x2={W - P} y1={y(0)} y2={y(0)} stroke="#e2e8f0" strokeDasharray="4 4" />
          {ranked.map(([sec, series]) => {
            const pts = days.map((dd, i) => series[dd] != null ? [x(i), y(series[dd])] : null).filter(Boolean) as number[][];
            return (
              <g key={sec} data-series={sec}>
                {pts.length > 1 ? <polyline points={pts.map((p) => p.join(",")).join(" ")} fill="none" stroke={COLORS[sec] ?? "#94a3b8"} strokeWidth={2.5} className="line" /> : null}
                {pts.map((p, i) => <circle key={i} cx={p[0]} cy={p[1]} r={4.5} fill={COLORS[sec] ?? "#94a3b8"} />)}
              </g>
            );
          })}
        </svg> : null}
        {days.length >= 2 ? <ul className="chart-legend">
          {ranked.map(([sec, series]) => <li key={sec}><i style={{ background: COLORS[sec] ?? "#94a3b8" }} />{SECTOR_LABEL[sec] ?? sec}<b className="num">{(series[latest!] ?? 0).toFixed(2)}</b></li>)}
        </ul> : null}
      </section>
      <section className="panel">
        <header className="panel-h"><h2>Race for the top 10</h2><span className="src">{d.race.length} moments</span></header>
        <Race frames={d.race} />
      </section>
    </div>
  );
}
