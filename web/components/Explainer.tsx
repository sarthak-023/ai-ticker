"use client";
import { Activity, BadgeCheck, Sparkles, TrendingUp, X } from "lucide-react";
import { useEffect, useState } from "react";

const KEY = "ai-ticker:explainer-hidden";
const ITEMS = [
  { icon: Activity, term: "Momentum", text: "how fast it is gaining stars, downloads and mentions vs. its field. Attention, not quality." },
  { icon: TrendingUp, term: "24h", text: "change in momentum since yesterday." },
  { icon: Sparkles, term: "New listing", text: "first time in its field's top 10." },
  { icon: BadgeCheck, term: "Source tag", text: "where each number comes from and when." },
];

/** A one-line legend of the terms used on the page; can be hidden (remembered in this browser). */
export default function Explainer() {
  const [open, setOpen] = useState(true);
  useEffect(() => {
    try { setOpen(localStorage.getItem(KEY) !== "1"); } catch {}
  }, []);
  if (!open) return null;
  return (
    <aside className="legendbar" aria-label="How to read this page">
      <ul>
        {ITEMS.map(({ icon: I, term, text }) => (
          <li key={term}><I size={15} aria-hidden /><b>{term}</b><span>{text}</span></li>
        ))}
      </ul>
      <button className="iconbtn" aria-label="Hide this guide" onClick={() => { setOpen(false); try { localStorage.setItem(KEY, "1"); } catch {} }}>
        <X size={16} />
      </button>
    </aside>
  );
}
