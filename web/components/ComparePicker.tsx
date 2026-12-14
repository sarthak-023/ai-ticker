"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { PUBLIC_API, type Ticker } from "@/lib/api";

export default function ComparePicker({ ids, names = {} }: { ids: string[]; names?: Record<string, string> }) {
  const [q, setQ] = useState("");
  const [hits, setHits] = useState<Ticker[]>([]);
  const router = useRouter();
  useEffect(() => {
    if (q.trim().length < 2) { setHits([]); return; }
    const ctl = new AbortController();
    const t = setTimeout(() => {
      fetch(`${PUBLIC_API}/search?q=${encodeURIComponent(q.trim())}&limit=8`, { signal: ctl.signal })
        .then((r) => r.json()).then((d) => setHits(d.tickers.filter((x: Ticker) => x.kind === "model"))).catch(() => {});
    }, 200);
    return () => { clearTimeout(t); ctl.abort(); };
  }, [q]);
  const go = (next: string[]) => router.push(`/compare?ids=${next.map(encodeURIComponent).join(",")}`);
  return (
    <div className="picker">
      <input aria-label="Add a model to compare" placeholder="Add a model (e.g. claude, gemini, qwen)…" value={q} onChange={(e) => setQ(e.target.value)} />
      {hits.length ? (
        <ul>
          {hits.map((h) => (
            <li key={h.id}><button data-add={h.id} onClick={() => { setQ(""); setHits([]); if (!ids.includes(h.id)) go([...ids, h.id].slice(0, 8)); }}>{h.name}</button></li>
          ))}
        </ul>
      ) : null}
      {ids.length ? (
        <div className="chips">{ids.map((i) => <a key={i} href="#" title={`Remove ${names[i] ?? i}`} onClick={(e) => { e.preventDefault(); go(ids.filter((x) => x !== i)); }}>{names[i] ?? i} ✕</a>)}</div>
      ) : null}
    </div>
  );
}
