import Link from "next/link";
import { tickerHref, type Ticker } from "@/lib/api";
import { ago, heat, SECTOR_LABEL, signed, SOURCE_LABEL, symbol, utc } from "@/lib/format";
import { HypeBadge } from "./Badges";
import { Info } from "lucide-react";
import type { ReactNode } from "react";
import { Spotlight } from "./fx";
import { BOARD_ICON, SectorIcon } from "./icons";
import WatchStar from "./WatchStar";

/** A small (i) that explains a term on hover or keyboard focus. */
export function Tip({ text }: { text: string }) {
  return (
    <span className="tip" tabIndex={0} aria-label={text}>
      <Info size={13} aria-hidden />
      <span role="tooltip">{text}</span>
    </span>
  );
}

/** Where a number came from and when. Shown next to every number on the site. */
export function Src({ source, ts, label }: { source: string; ts?: string | null; label?: string }) {
  return (
    <span className="src" title={`${SOURCE_LABEL[source] ?? source}${ts ? " · " + utc(ts) : ""}`} data-src={source}>
      {label ?? SOURCE_LABEL[source] ?? source}
      {ts ? ` · ${ago(ts)}` : ""}
    </span>
  );
}

export function Change({ value, digits = 2 }: { value: number | null | undefined; digits?: number }) {
  const cls = value == null ? "flat" : value > 0 ? "up" : value < 0 ? "down" : "flat";
  return <span className={`num ${cls}`}>{signed(value, digits)}</span>;
}

export function SectorChip({ sector }: { sector: string }) {
  return <span className={`chip sec-${sector}`}><SectorIcon sector={sector} size={11} />{SECTOR_LABEL[sector] ?? sector}</span>;
}

export function Sparkline({ points, w = 120, h = 32, lowerIsBetter = false }: { points: [string, number][]; w?: number; h?: number; lowerIsBetter?: boolean }) {
  if (points.length < 2) return <span className="muted small">building history…</span>;
  const xs = points.map((p) => new Date(p[0]).getTime());
  const ys = points.map((p) => p[1]);
  const [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const sx = (x: number) => (x1 === x0 ? w / 2 : ((x - x0) / (x1 - x0)) * (w - 2) + 1);
  const sy = (y: number) => (y1 === y0 ? h / 2 : h - 1 - ((y - y0) / (y1 - y0)) * (h - 2));
  const d = points.map((p, i) => `${i ? "L" : "M"}${sx(xs[i]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(" ");
  const delta = ys[ys.length - 1] - ys[0];
  const tone = delta === 0 ? "flat" : (delta > 0) !== lowerIsBetter ? "up" : "down";
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className={`spark ${tone}`} role="img"
      aria-label={`from ${ys[0]} to ${ys[ys.length - 1]}`}>
      <path d={d} fill="none" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function BoardTable({ title, tickers, asOf, empty, hint, kind, tip, bare }: {
  title: string; tickers: Ticker[]; asOf: string | null; empty: string; hint?: string; kind?: string; tip?: string; bare?: boolean;
}) {
  const Icon = kind ? BOARD_ICON[kind] : null;
  const max = Math.max(...tickers.map((t) => Math.abs(t.score ?? 0)), 0.0001);
  return (
    <section className={bare ? "board" : "panel board"} data-board={title}>
      <header className={bare ? "board-h" : "panel-h"}>
        {bare ? <p className="desc">{Icon ? <Icon size={14} className="h-ic" aria-hidden /> : null}{tip}</p>
          : <h2>{Icon ? <Icon size={15} className="h-ic" aria-hidden /> : null}{title}{tip ? <Tip text={tip} /> : null}</h2>}
        <Src source="ai-ticker" ts={asOf} label="momentum" />
      </header>
      {hint ? <p className="hint">{hint}</p> : null}
      {tickers.length === 0 ? (
        <p className="empty">{empty}</p>
      ) : (
        <table className="lb">
          <thead>
            <tr><th className="w-rank">#</th><th>Name</th><th className="w-field hide-sm">Field</th><th className="r w-num">Momentum</th><th className="r w-ch">24h</th><th className="w-star"><span className="sr">Watch</span></th></tr>
          </thead>
          <tbody>
            {tickers.map((t, i) => (
              <tr key={t.id} style={{ "--i": i } as React.CSSProperties}>
                <td className="rank num">{i + 1}</td>
                <td className="tkc">
                  <div className="symline"><Link href={tickerHref(t.id)} className="sym one">{symbol(t.name)}</Link><HypeBadge hype={t.hype} why={t.hype_why} /></div>
                  <span className="nm" title={t.name}>{t.name}</span>
                </td>
                <td className="hide-sm field"><SectorIcon sector={t.sector} size={13} /> {SECTOR_LABEL[t.sector] ?? t.sector}</td>
                <td className="r">
                  <span className="num strong">{t.score == null ? "—" : t.score.toFixed(2)}</span>
                  <span className={`heatword ${heat(t.score).cls}`}>{heat(t.score).word}</span>
                  <span className="mbar" aria-hidden><i style={{ width: `${Math.max(4, (Math.abs(t.score ?? 0) / max) * 100)}%` }} /></span>
                </td>
                <td className="r"><Change value={t.ch24} /></td>
                <td className="r"><WatchStar id={t.id} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}

export function Panel({ title, right, children, className, ...rest }: { title: ReactNode; right?: ReactNode; children: ReactNode; className?: string } & Record<string, unknown>) {
  return (
    <Spotlight className={`panel ${className ?? ""}`} {...rest}>
      <header className="panel-h"><h2>{title}</h2>{right}</header>
      {children}
    </Spotlight>
  );
}
