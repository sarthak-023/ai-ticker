"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function Search({ initial = "" }: { initial?: string }) {
  const [q, setQ] = useState(initial);
  const router = useRouter();
  return (
    <form role="search" className="search" onSubmit={(e) => { e.preventDefault(); if (q.trim().length > 1) router.push(`/search?q=${encodeURIComponent(q.trim())}`); }}>
      <input aria-label="Search models, tools and repos" placeholder="Search models, tools, repos…" value={q} onChange={(e) => setQ(e.target.value)} />
    </form>
  );
}
