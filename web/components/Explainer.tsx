"use client";
import { Activity, BadgeCheck, Sparkles, TrendingUp, X } from "lucide-react";
import { useEffect, useState } from "react";
import type { Key } from "@/lib/i18n-dict";
import { useT } from "./I18n";

const KEY = "ai-ticker:explainer-hidden";
const ITEMS = [
  { icon: Activity, term: "lg.momentum" }, { icon: TrendingUp, term: "lg.24h" },
  { icon: Sparkles, term: "lg.listing" }, { icon: BadgeCheck, term: "lg.source" },
];

/** A one-line legend of the terms used on the page; can be hidden (remembered in this browser). */
export default function Explainer() {
  const [open, setOpen] = useState(true);
  const t = useT();
  useEffect(() => {
    try { setOpen(localStorage.getItem(KEY) !== "1"); } catch {}
  }, []);
  if (!open) return null;
  return (
    <aside className="legendbar" aria-label="How to read this page">
      <ul>
        {ITEMS.map(({ icon: I, term }) => (
          <li key={term}><I size={15} aria-hidden /><b>{t(term as Key)}</b><span>{t(`${term}.t` as Key)}</span></li>
        ))}
      </ul>
      <button className="iconbtn" aria-label="Hide this guide" onClick={() => { setOpen(false); try { localStorage.setItem(KEY, "1"); } catch {} }}>
        <X size={16} />
      </button>
    </aside>
  );
}
