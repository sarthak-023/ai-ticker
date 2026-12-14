"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useT } from "./I18n";

export default function Search({ initial = "" }: { initial?: string }) {
  const [q, setQ] = useState(initial);
  const router = useRouter();
  const t = useT();
  return (
    <form role="search" className="search" onSubmit={(e) => { e.preventDefault(); if (q.trim().length > 1) router.push(`/search?q=${encodeURIComponent(q.trim())}`); }}>
      <input aria-label={t("search.ph")} placeholder={t("search.ph")} value={q} onChange={(e) => setQ(e.target.value)} />
    </form>
  );
}
