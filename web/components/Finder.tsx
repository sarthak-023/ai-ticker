"use client";
import { Search } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useT } from "./I18n";

const EXAMPLES = ["clone my voice", "free model for coding on my laptop", "make a short video from a photo",
  "cheapest model to summarize emails", "transcribe podcasts offline", "best open source model for chat"];

export default function Finder({ initial = "" }: { initial?: string }) {
  const [q, setQ] = useState(initial);
  const router = useRouter();
  const t = useT();
  const go = (v: string) => { setQ(v); if (v.trim().length > 1) router.push(`/discover?q=${encodeURIComponent(v.trim())}`); };
  return (
    <div className="finder">
      <form role="search" onSubmit={(e) => { e.preventDefault(); go(q); }}>
        <Search size={18} aria-hidden />
        <input aria-label={t("disc.ph")} placeholder={t("disc.ph")} value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn primary" type="submit">{t("disc.find")}</button>
      </form>
      <div className="examples"><span className="muted small">{t("disc.try")}</span>
        {EXAMPLES.map((x) => <button key={x} className="fchip" onClick={() => go(x)}>{x}</button>)}
      </div>
    </div>
  );
}
