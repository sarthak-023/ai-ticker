import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import { Src } from "@/components/bits";
import ComparePicker from "@/components/ComparePicker";
import { api, tickerHref, type CompareData } from "@/lib/api";
import { fmt, symbol } from "@/lib/format";

const CAT: Record<string, string> = {
  reasoning: "Reasoning", coding: "Coding", math: "Math", knowledge: "Knowledge & domains", agents: "Agents",
  multimodal: "Multimodal", preference: "Human preference (Elo)", openness: "Openness", other: "Other", price: "Price",
};
const STARTERS = ["or:anthropic/claude-opus-5.5", "or:openai/gpt-6.3-astra", "or:google/gemini-4-carbon", "hf:Qwen/Qwen4-35B-A3B"];

export default function ComparePage({ searchParams }: PageProps<"/compare">) {
  return (
    <>
      <div className="hero">
        <div>
          <h1>Compare models</h1>
          <p className="lede">Every published benchmark, side by side. Each number shows its source and date. Gaps say
            &ldquo;not reported&rdquo;, and scores a lab published about its own model are kept in separate rows.</p>
        </div>
      </div>
      <Suspense fallback={<p className="muted">Loading…</p>}>
        <Body searchParams={searchParams} />
      </Suspense>
    </>
  );
}

async function Body({ searchParams }: { searchParams: PageProps<"/compare">["searchParams"] }) {
  await connection();
  const sp = await searchParams;
  const raw = typeof sp.ids === "string" ? sp.ids : "";
  const ids = raw ? raw.split(",").filter(Boolean).slice(0, 8) : STARTERS;
  const data = await api<CompareData>(`/compare?ids=${ids.map(encodeURIComponent).join(",")}`);
  const models = data?.models ?? [];
  return (
    <div className="grid">
      <section className="panel span12"><ComparePicker ids={models.map((m) => m.id)} names={Object.fromEntries(models.map((m) => [m.id, m.name]))} /></section>
      <p className="span12 legend">
        <span className="lg best-sw" /> best in the row · <span className="selfrep">amber note</span> = the lab&rsquo;s own claim, not independently checked ·
        hover a value to see how it was measured
      </p>
      <section className="panel span12 cmp" data-testid="compare">
        {!data || !models.length ? <p className="pad muted">Add models above to compare them.</p> : (
          <table>
            <thead>
              <tr><th>Benchmark</th>{models.map((m) => <th key={m.id} className="r"><Link href={tickerHref(m.id)} className="sym">{symbol(m.name)}</Link></th>)}</tr>
            </thead>
            <tbody>
              {data.groups.map((g) => [
                <tr key={g.category} className="cat"><td colSpan={models.length + 1}>{CAT[g.category] ?? g.category}</td></tr>,
                ...g.rows.map((r) => (
                  <tr key={g.category + r.benchmark} data-row={r.benchmark}>
                    <td className="bname">{r.benchmark.replace(" (self-reported)", "")}{r.lower_is_better ? <span className="muted small"> (lower is better)</span> : null}
                      {!r.independent ? <div className="selfrep">reported by the model&rsquo;s authors</div> : null}</td>
                    {models.map((m) => {
                      const c = r.cells[m.id];
                      return (
                        <td key={m.id} className={`cell ${r.best.includes(m.id) ? "best" : ""}`} title={c ? `${c.setting}${c.detail ? " · " + c.detail : ""}${c.others ? ` · ${c.others} other result(s)` : ""}` : undefined}>
                          {c ? <><span className="num">{r.unit === "$" ? `$${c.score}` : fmt(c.score)}{r.unit === "%" ? "%" : ""}</span><br /><Src source={c.source} ts={c.date} label={undefined} /></> : <span className="nr">not reported</span>}
                        </td>
                      );
                    })}
                  </tr>
                )),
              ])}
            </tbody>
          </table>
        )}
        {data?.credits.length ? <p className="pad small muted">Sources: {data.credits.join(" · ")}</p> : null}
      </section>
    </div>
  );
}
