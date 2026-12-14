import Link from "next/link";
import { tickerHref, type Ticker } from "@/lib/api";
import { ago, SECTOR_LABEL, signed, SOURCE_LABEL, symbol, utc } from "@/lib/format";
import WatchStar from "./WatchStar";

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
  return <span className={`chip sec-${sector}`}>{SECTOR_LABEL[sector] ?? sector}</span>;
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

export function BoardTable({ title, tickers, asOf, empty, hint }: { title: string; tickers: Ticker[]; asOf: string | null; empty: string; hint?: string }) {
  return (
    <section className="panel board" data-board={title}>
      <header className="panel-h">
        <h2>{title}</h2>
        <Src source="ai-ticker" ts={asOf} label="momentum" />
      </header>
      {hint ? <p className="hint">{hint}</p> : null}
      {tickers.length === 0 ? (
        <p className="muted pad">{empty}</p>
      ) : (
        <table>
          <thead>
            <tr><th>Ticker</th><th className="r w-num">Momentum</th><th className="r w-ch">24h</th><th className="w-star" aria-label="watch" /></tr>
          </thead>
          <tbody>
            {tickers.map((t) => (
              <tr key={t.id}>
                <td className="tkc">
                  <div className="tk"><Link href={tickerHref(t.id)} className="sym">{symbol(t.name)}</Link><SectorChip sector={t.sector} /></div>
                  <div className="nm" title={t.name}>{t.name}</div>
                </td>
                <td className="r num">{t.score == null ? "—" : t.score.toFixed(2)}</td>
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
