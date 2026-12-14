import { connection } from "next/server";
import { Suspense } from "react";
import { api, type SourceHealth } from "@/lib/api";
import { ago, SOURCE_LABEL, utc } from "@/lib/format";

export const metadata = { title: "Data freshness", description: "When each data source last delivered." };

export default function Status() {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">Status</p>
        <h1>Data freshness</h1>
        <p className="lede">When each source last delivered data. A source that is failing or not configured is shown honestly here.</p>
      </section>
      <Suspense fallback={<div className="skeleton" />}><Table /></Suspense>
    </>
  );
}

const NAME: Record<string, string> = { ...SOURCE_LABEL, feeds: "Papers + lab blogs", bench_openrouter: "AA + Design Arena (via OpenRouter)", hfevals: "HF self-reported scores" };

async function Table() {
  await connection();
  const d = await api<{ sources: SourceHealth[] }>("/sources");
  return (
    <section className="panel cmp" data-testid="status">
      <table>
        <thead><tr><th>Source</th><th>State</th><th>Last success</th><th className="r">Items</th><th className="r">Failures (24h)</th><th>Note</th></tr></thead>
        <tbody>
          {(d?.sources ?? []).map((s) => {
            const fresh = s.last_ok && Date.now() - new Date(s.last_ok).getTime() < 3 * 3600_000;
            const state = !s.last_ok ? "down" : fresh ? "ok" : "stale";
            return (
              <tr key={s.source} data-source={s.source}>
                <td><b>{NAME[s.source] ?? s.source}</b></td>
                <td><span className={`state st-${state}`}>{state === "ok" ? "Fresh" : state === "stale" ? "Stale" : "Not delivering"}</span></td>
                <td title={utc(s.last_ok)}>{s.last_ok ? ago(s.last_ok) : "never"}</td>
                <td className="r num">{s.last_items ?? "—"}</td>
                <td className="r num">{s.failures_24h}</td>
                <td className="muted small">{s.last_error || "—"}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
