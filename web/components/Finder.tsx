"use client";
import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";

const EXAMPLES = ["clone my voice", "free model for coding on my laptop", "make a short video from a photo",
  "cheapest model to summarize emails", "transcribe podcasts offline", "best open source model for chat"];

export default function Finder({ initial = "" }: { initial?: string }) {
  const [q, setQ] = useState(initial);
  const router = useRouter();
  const go = (v: string) => { setQ(v); if (v.trim().length > 1) router.push(`/discover?q=${encodeURIComponent(v.trim())}`); };
  return (
    <div className="finder">
      <form role="search" onSubmit={(e) => { e.preventDefault(); go(q); }}>
        <Search size={18} aria-hidden />
        <input aria-label="Describe what you want to do" placeholder="Describe what you want to do, e.g. “clone my voice”" value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn primary" type="submit">Find</button>
      </form>
      <div className="examples"><span className="muted small">Try:</span>
        {EXAMPLES.map((x) => <button key={x} className="fchip" onClick={() => go(x)}>{x}</button>)}
      </div>
    </div>
  );
}
