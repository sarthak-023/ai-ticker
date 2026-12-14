"use client";
import { motion, useReducedMotion } from "motion/react";
import { Pause, Play } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { tickerHref } from "@/lib/api";
import { SECTOR_LABEL, utc } from "@/lib/format";

type Frame = { ts: string; top: { id: string; name: string; sector: string; value: number }[] };

/** Top-10 momentum at each scoring run, played as a race. Bars slide to their new rank. */
export default function Race({ frames }: { frames: Frame[] }) {
  const reduce = useReducedMotion();
  const [i, setI] = useState(Math.max(frames.length - 1, 0));
  const [playing, setPlaying] = useState(false);
  useEffect(() => {
    if (!playing || frames.length < 2) return;
    const t = setInterval(() => setI((x) => { if (x >= frames.length - 1) { setPlaying(false); return x; } return x + 1; }), 1100);
    return () => clearInterval(t);
  }, [playing, frames.length]);
  if (!frames.length) return <p className="empty">No history yet.</p>;
  const f = frames[i];
  const max = Math.max(...f.top.map((r) => r.value), 0.001);
  return (
    <div className="race" data-testid="race">
      <div className="race-ctl">
        <button className="btn" onClick={() => { if (i >= frames.length - 1) setI(0); setPlaying((p) => !p); }} data-testid="race-play" aria-pressed={playing}>
          {playing ? <><Pause size={15} /> Pause</> : <><Play size={15} /> Play the race</>}
        </button>
        <input type="range" min={0} max={frames.length - 1} value={i} onChange={(e) => { setPlaying(false); setI(+e.target.value); }} aria-label="Moment in time" />
        <span className="src" data-testid="race-ts">{utc(f.ts)}</span>
      </div>
      <ol className="bars">
        {f.top.map((r, n) => (
          <motion.li key={r.id} layout={!reduce} transition={{ type: "spring", stiffness: 300, damping: 30 }}>
            <span className="rk">{n + 1}</span>
            <div className="bar-wrap">
              <motion.span className={`bar s-${r.sector}`} animate={{ width: `${Math.max(6, (r.value / max) * 100)}%` }} transition={{ duration: reduce ? 0 : 0.6 }} />
              <Link href={tickerHref(r.id)} className="bar-label">{r.name.split(": ").pop()}</Link>
            </div>
            <span className="num">{r.value.toFixed(2)}</span>
            <span className="muted small hide-sm">{SECTOR_LABEL[r.sector] ?? r.sector}</span>
          </motion.li>
        ))}
      </ol>
    </div>
  );
}
