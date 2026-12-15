"use client";
import { Activity } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { PUBLIC_API, tickerHref } from "@/lib/api";
import { ago, heat, utc } from "@/lib/format";

type Series = { id: string; name: string; sector: string; score: number; ch24: number | null; points: [string, number][] };
type Data = { series: Series[]; latest: string | null; hours: number; source: string };

const COLORS = ["#6366f1", "#0ea5e9", "#a855f7", "#10b981", "#f59e0b", "#ef4444", "#14b8a6", "#ec4899"];
const W = 900, H = 320, PL = 44, PR = 210, PT = 18, PB = 34;
const short = (n: string) => (n.includes(": ") ? n.split(": ").slice(1).join(": ") : n.split("/").pop()!) ;

/** Live line chart of the top models' momentum. Polls every 30 s; new points slide in without a reload. */
export default function LiveChart({ initial, sector }: { initial: Data | null; sector?: string }) {
  const [data, setData] = useState<Data | null>(initial);
  const [hidden, setHidden] = useState<Set<string>>(new Set());
  const [hover, setHover] = useState<number | null>(null);
  const [checked, setChecked] = useState(Date.now());
  const [now, setNow] = useState(Date.now());
  const svg = useRef<SVGSVGElement>(null);

  const load = useCallback(async () => {
    try {
      const r = await fetch(`${PUBLIC_API}/chart/top?n=8&hours=48${sector ? `&sector=${sector}` : ""}`, { cache: "no-store" });
      if (r.ok) { setData(await r.json()); setChecked(Date.now()); }
    } catch { /* keep the last data */ }
  }, [sector]);
  useEffect(() => { const t = setInterval(load, 30000); const c = setInterval(() => setNow(Date.now()), 1000); return () => { clearInterval(t); clearInterval(c); }; }, [load]);
  useEffect(() => { const onShow = () => load(); window.addEventListener("focus", onShow); return () => window.removeEventListener("focus", onShow); }, [load]);

  const series = (data?.series ?? []).map((s, i) => ({ ...s, color: COLORS[i % COLORS.length] }));
  const shown = series.filter((s) => !hidden.has(s.id));
  const { x, y, t0, t1, lo, hi, times } = useMemo(() => {
    const all = shown.flatMap((s) => s.points);
    const ts = all.map((p) => new Date(p[0]).getTime());
    const vs = all.map((p) => p[1]);
    let a = Math.min(...ts), b = Math.max(...ts);
    if (!isFinite(a)) { a = Date.now() - 3600_000; b = Date.now(); }
    if (a === b) { a -= 1800_000; b += 1800_000; }
    let l = Math.min(...vs), h = Math.max(...vs);
    if (!isFinite(l)) { l = 0; h = 1; }
    const pad = (h - l) * 0.12 || 0.5; l -= pad; h += pad;
    return {
      t0: a, t1: b, lo: l, hi: h,
      x: (t: number) => PL + ((t - a) / (b - a)) * (W - PL - PR),
      y: (v: number) => PT + (1 - (v - l) / (h - l)) * (H - PT - PB),
      times: [...new Set(ts)].sort((p, q) => p - q),
    };
  }, [shown]);

  const onMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!svg.current || !times.length) return;
    const r = svg.current.getBoundingClientRect();
    const px = ((e.clientX - r.left) / r.width) * W;
    const t = t0 + ((px - PL) / (W - PL - PR)) * (t1 - t0);
    setHover(times.reduce((best, cur) => (Math.abs(cur - t) < Math.abs(best - t) ? cur : best), times[0]));
  };
  const onePoint = shown.every((s) => s.points.length < 2);
  const ticks = [lo, (lo + hi) / 2, hi];
  const xticks = [t0, (t0 + t1) / 2, t1];
  // end labels: keep them from overlapping by nudging down
  const ends = shown.map((s) => ({ s, v: s.points.at(-1)?.[1] ?? s.score })).sort((a, b) => b.v - a.v);
  let last = -Infinity;
  const labelY = new Map<string, number>();
  for (const e of ends) { const yy = Math.max(y(e.v), last + 16); labelY.set(e.s.id, yy); last = yy; }

  return (
    <section className="panel livechart" data-testid="livechart">
      <header className="panel-h">
        <h2><Activity size={15} className="h-ic" aria-hidden /> Live chart: top models by momentum</h2>
        <span className="lc-status"><span className="pulse" aria-hidden /> updated {ago(new Date(checked).toISOString(), now)} · data {ago(data?.latest, now)}</span>
      </header>
      {!shown.length ? <p className="empty">No scored models yet. The chart fills as data arrives.</p> : (
        <div className="lc-body">
          <svg ref={svg} viewBox={`0 0 ${W} ${H}`} className="lc-svg" role="img" aria-label="Momentum of the top models over time"
            onPointerMove={onMove} onPointerLeave={() => setHover(null)}>
            <defs>
              {shown.map((s) => (
                <linearGradient key={s.id} id={`fill-${s.id.replace(/[^a-z0-9]/gi, "")}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={s.color} stopOpacity="0.18" /><stop offset="100%" stopColor={s.color} stopOpacity="0" />
                </linearGradient>
              ))}
            </defs>
            {ticks.map((v, i) => (
              <g key={i}><line x1={PL} x2={W - PR} y1={y(v)} y2={y(v)} className="lc-grid" /><text x={PL - 8} y={y(v) + 4} className="lc-axis" textAnchor="end">{v.toFixed(1)}</text></g>
            ))}
            {xticks.map((t, i) => <text key={i} x={x(t)} y={H - 10} className="lc-axis" textAnchor={i === 0 ? "start" : i === 2 ? "end" : "middle"}>{new Date(t).toISOString().slice(11, 16)} UTC</text>)}
            {shown.map((s) => {
              const pts = s.points.map((p) => [x(new Date(p[0]).getTime()), y(p[1])]);
              const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
              const end = pts.at(-1);
              return (
                <g key={s.id} data-line={s.id}>
                  {pts.length > 1 && s.id === shown[0].id ? <path d={`${d} L${end![0]},${H - PB} L${pts[0][0]},${H - PB} Z`} fill={`url(#fill-${s.id.replace(/[^a-z0-9]/gi, "")})`} /> : null}
                  {pts.length > 1 ? <path d={d} fill="none" stroke={s.color} strokeWidth={2.4} strokeLinejoin="round" className="lc-line" /> : null}
                  {end ? <><circle cx={end[0]} cy={end[1]} r={9} fill={s.color} opacity={0.18} className="lc-ping" /><circle cx={end[0]} cy={end[1]} r={4.5} fill={s.color} /></> : null}
                  {end ? <text x={W - PR + 10} y={labelY.get(s.id)! + 4} className="lc-label" fill={s.color}>{short(s.name).length > 20 ? short(s.name).slice(0, 19) + "…" : short(s.name)} <tspan className="lc-val">{(s.points.at(-1)?.[1] ?? s.score).toFixed(2)}</tspan></text> : null}
                </g>
              );
            })}
            {hover != null ? (
              <g className="lc-hover">
                <line x1={x(hover)} x2={x(hover)} y1={PT} y2={H - PB} />
                {shown.map((s) => { const p = s.points.find((q) => new Date(q[0]).getTime() === hover); return p ? <circle key={s.id} cx={x(hover)} cy={y(p[1])} r={5} fill="#fff" stroke={s.color} strokeWidth={2.5} /> : null; })}
              </g>
            ) : null}
          </svg>
          {hover != null ? (
            <div className="lc-tip" role="status" data-testid="lc-tip" style={{ left: `${Math.min(70, Math.max(2, ((x(hover) - 0) / W) * 100))}%` }}>
              <b>{utc(new Date(hover).toISOString())}</b>
              {shown.map((s) => { const p = s.points.find((q) => new Date(q[0]).getTime() === hover); return p ? <span key={s.id}><i style={{ background: s.color }} />{short(s.name)} <b className="num">{p[1].toFixed(2)}</b></span> : null; })}
              <small>Source: {data?.source}</small>
            </div>
          ) : null}
        </div>
      )}
      {onePoint && shown.length ? <p className="hint">Each model has one measurement so far, shown as a dot. Lines grow with every 10-minute update.</p> : null}
      <ul className="lc-legend" aria-label="Show or hide models">
        {series.map((s) => (
          <li key={s.id}>
            <button className={hidden.has(s.id) ? "off" : ""} aria-pressed={!hidden.has(s.id)} data-legend={s.id}
              onClick={() => setHidden((h) => { const n = new Set(h); if (n.has(s.id)) n.delete(s.id); else n.add(s.id); return n; })}>
              <i style={{ background: s.color }} />{short(s.name)}
            </button>
            <span className={`heatword ${heat(s.score).cls}`}>{heat(s.score).word}</span>
            <Link href={tickerHref(s.id)} className="small">open</Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
