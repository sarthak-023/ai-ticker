"use client";
import { Calculator } from "lucide-react";
import { useState } from "react";

type Row = { id: string; name: string; pin: number; pout: number };
const PRESETS = [
  { label: "Small chatbot (≈ 3,000 chats/month)", inp: 3, out: 1 },
  { label: "Support assistant (≈ 30,000 chats/month)", inp: 30, out: 10 },
  { label: "Coding agent, heavy daily use", inp: 200, out: 20 },
];

/** Monthly cost per model for the reader's own usage, from OpenRouter list prices. */
export default function CostCalculator({ rows }: { rows: Row[] }) {
  const [inp, setInp] = useState(10);
  const [out, setOut] = useState(2);
  if (!rows.length) return null;
  const costs = rows.map((r) => ({ ...r, cost: inp * r.pin + out * r.pout }));
  const min = Math.min(...costs.map((c) => c.cost));
  const max = Math.max(...costs.map((c) => c.cost), 0.0001);
  return (
    <section className="panel span12 calc" data-testid="calculator">
      <header className="panel-h"><h2><Calculator size={15} className="h-ic" /> What would it cost me per month?</h2><span className="src">OpenRouter list prices</span></header>
      <div className="calc-in">
        <label>Tokens sent to the model per month (millions)<input type="number" min={0} step={1} value={inp} onChange={(e) => setInp(Math.max(0, +e.target.value))} data-testid="calc-in" /></label>
        <label>Tokens the model writes per month (millions)<input type="number" min={0} step={1} value={out} onChange={(e) => setOut(Math.max(0, +e.target.value))} data-testid="calc-out" /></label>
        <div className="presets">{PRESETS.map((p) => <button key={p.label} className="fchip" onClick={() => { setInp(p.inp); setOut(p.out); }}>{p.label}</button>)}</div>
        <p className="hint">1 million tokens is roughly 750,000 words. Prices are per million tokens: input × your input + output × your output.</p>
      </div>
      <ul className="calc-out">
        {costs.sort((a, b) => a.cost - b.cost).map((c) => (
          <li key={c.id} className={c.cost === min ? "cheapest" : ""} data-cost={c.cost.toFixed(2)} data-model={c.id}>
            <span className="cn">{c.name}{c.cost === min ? <span className="hype hy-proven">Cheapest</span> : null}</span>
            <span className="cbar"><i style={{ width: `${Math.max(3, (c.cost / max) * 100)}%` }} /></span>
            <span className="num strong">${c.cost.toLocaleString("en", { maximumFractionDigits: 2, minimumFractionDigits: 2 })}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
