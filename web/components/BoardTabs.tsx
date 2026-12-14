"use client";
import { Children, useState, type ReactNode } from "react";

/** One leaderboard with tabs instead of four side-by-side boards (no empty columns while a board has no data yet). */
export default function BoardTabs({ tabs, children }: { tabs: { key: string; label: string; count: number }[]; children: ReactNode }) {
  const first = tabs.find((t) => t.count > 0)?.key ?? tabs[0].key;
  const [active, setActive] = useState(first);
  const panels = Children.toArray(children);
  return (
    <div className="tabs">
      <div className="tablist" role="tablist" aria-label="Leaderboards">
        {tabs.map((t) => (
          <button key={t.key} role="tab" id={`tab-${t.key}`} aria-selected={active === t.key} aria-controls={`panel-${t.key}`}
            className={active === t.key ? "tab on" : "tab"} onClick={() => setActive(t.key)}>
            {t.label}<span className="count">{t.count}</span>
          </button>
        ))}
      </div>
      {panels.map((p, i) => (
        <div key={tabs[i].key} id={`panel-${tabs[i].key}`} role="tabpanel" aria-labelledby={`tab-${tabs[i].key}`} hidden={active !== tabs[i].key}>
          {p}
        </div>
      ))}
    </div>
  );
}
