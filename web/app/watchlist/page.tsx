"use client";
import { useEffect, useState } from "react";
import { BoardTable } from "@/components/bits";
import { readWatch } from "@/components/WatchStar";
import { useT } from "@/components/I18n";
import { PUBLIC_API, type Ticker } from "@/lib/api";

export default function Watchlist() {
  const [rows, setRows] = useState<Ticker[] | null>(null);
  const t = useT();
  useEffect(() => {
    const load = async () => {
      const ids = readWatch();
      const got = await Promise.all(ids.map((id) => fetch(`${PUBLIC_API}/tickers/${id}`).then((r) => (r.ok ? r.json() : null)).catch(() => null)));
      setRows(got.filter(Boolean).map((d) => d.ticker));
    };
    load();
    window.addEventListener("watch-change", load);
    return () => window.removeEventListener("watch-change", load);
  }, []);
  return (
    <>
      <h1>{t("watch.title")}</h1>
      <p className="lede">{t("watch.lede")} <a href="/account">Use it on another device →</a></p>
      {rows === null ? <p className="muted">Loading…</p> : (
        <BoardTable title="Your tickers" tickers={rows} asOf={null} empty="Nothing starred yet. Tap ☆ next to any ticker." />
      )}
    </>
  );
}
