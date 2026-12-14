import { connection } from "next/server";
import { Suspense } from "react";
import { BoardTable } from "@/components/bits";
import { api, type Ticker } from "@/lib/api";

export default function SearchPage({ searchParams }: PageProps<"/search">) {
  return <Suspense fallback={<p className="muted">Searching…</p>}><Results searchParams={searchParams} /></Suspense>;
}

async function Results({ searchParams }: { searchParams: PageProps<"/search">["searchParams"] }) {
  await connection();
  const q = (await searchParams).q;
  const term = typeof q === "string" ? q : "";
  const d = term.length > 1 ? await api<{ tickers: Ticker[] }>(`/search?q=${encodeURIComponent(term)}`) : null;
  return (
    <>
      <h1>Search: {term || "…"}</h1>
      <BoardTable title={`${d?.tickers.length ?? 0} results`} tickers={d?.tickers ?? []} asOf={null} empty="Nothing found. Try a shorter name." />
    </>
  );
}
