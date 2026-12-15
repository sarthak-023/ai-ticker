"use client";
import { BellRing, Copy, Rss, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { useT } from "@/components/I18n";
import { PUBLIC_API, type Ticker } from "@/lib/api";
import { deviceToken } from "@/lib/device";
import { ago, SECTOR_LABEL } from "@/lib/format";

type Rule = { id: number; kind: string; sector: string | null; ticker_id: string | null; ticker_name: string | null; threshold: number | null };
type Hit = { rule_id: number; key: string; title: string; url: string; ts: string };
const KINDS = [
  { k: "listing_in_sector", label: "Something new breaks into the top 10 of a field" },
  { k: "watched_trending", label: "A model I care about is trending or discussed" },
  { k: "new_benchmark", label: "A model I care about gets a new benchmark score" },
  { k: "price_drop", label: "A model gets cheaper" },
];

export default function Alerts() {
  const t = useT();
  const [token, setToken] = useState("");
  const [feedToken, setFeedToken] = useState("");
  const [rules, setRules] = useState<Rule[]>([]);
  const [hits, setHits] = useState<Hit[]>([]);
  const [kind, setKind] = useState("listing_in_sector");
  const [sector, setSector] = useState("video");
  const [model, setModel] = useState<Ticker | null>(null);
  const [q, setQ] = useState("");
  const [found, setFound] = useState<Ticker[]>([]);
  const [pct, setPct] = useState(10);
  const [msg, setMsg] = useState("");
  const [notify, setNotify] = useState(false);
  const seen = useRef<Set<string>>(new Set());

  const load = useCallback(async (tok: string) => {
    const d = await (await fetch(`${PUBLIC_API}/alerts`, { headers: { "X-Device-Token": tok } })).json();
    setRules(d.rules); setHits(d.hits); setFeedToken(d.feed_token ?? "");
    if (notify && "Notification" in window && Notification.permission === "granted") {
      for (const h of d.hits as Hit[]) {
        const id = `${h.rule_id}:${h.key}`;
        if (seen.current.size && !seen.current.has(id)) new Notification("ai-ticker", { body: h.title });
      }
    }
    seen.current = new Set((d.hits as Hit[]).map((h) => `${h.rule_id}:${h.key}`));
  }, [notify]);

  useEffect(() => { deviceToken().then((tok) => { setToken(tok); load(tok); }); }, [load]);
  useEffect(() => { if (!token) return; const i = setInterval(() => load(token), 60000); return () => clearInterval(i); }, [token, load]);
  useEffect(() => { setNotify("Notification" in window && Notification.permission === "granted"); }, []);
  useEffect(() => {
    if (q.trim().length < 2) { setFound([]); return; }
    const c = new AbortController();
    const tm = setTimeout(() => fetch(`${PUBLIC_API}/search?q=${encodeURIComponent(q)}&limit=6`, { signal: c.signal })
      .then((r) => r.json()).then((d) => setFound(d.tickers)).catch(() => {}), 200);
    return () => { clearTimeout(tm); c.abort(); };
  }, [q]);

  const needsModel = kind !== "listing_in_sector";
  const create = async () => {
    setMsg("");
    const body = { token, kind, sector: needsModel ? null : sector, ticker_id: needsModel ? model?.id : null, threshold: kind === "price_drop" ? pct : null };
    const r = await fetch(`${PUBLIC_API}/alerts`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    if (!r.ok) { setMsg((await r.json()).detail ?? "Could not create the alert."); return; }
    setMsg("Alert created."); setModel(null); setQ(""); load(token);
  };
  const remove = async (id: number) => { await fetch(`${PUBLIC_API}/alerts/${id}`, { method: "DELETE", headers: { "X-Device-Token": token } }); load(token); };
  // The feed has its own code: the device token never goes into a URL.
  const feed = feedToken ? `${PUBLIC_API}/alerts/feed/${feedToken}.xml` : "";
  const describe = (r: Rule) => r.kind === "listing_in_sector" ? `New listing in ${SECTOR_LABEL[r.sector ?? ""] ?? r.sector}`
    : r.kind === "price_drop" ? `${r.ticker_name ?? r.ticker_id} gets at least ${r.threshold}% cheaper`
    : r.kind === "new_benchmark" ? `New benchmark score for ${r.ticker_name ?? r.ticker_id}` : `${r.ticker_name ?? r.ticker_id} is trending or discussed`;

  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">{t("nav.alerts")}</p>
        <h1>Get told when it matters</h1>
        <p className="lede">Pick what you care about. No account or email needed: alerts belong to this browser, and you can follow them by RSS, browser notifications, or Telegram and email when the site has them switched on.</p>
      </section>
      <div className="main2">
        <section className="panel" data-testid="alert-form">
          <header className="panel-h"><h2>New alert</h2></header>
          <div className="form">
            <label>Tell me when…
              <select value={kind} onChange={(e) => setKind(e.target.value)} data-testid="kind">
                {KINDS.map((k) => <option key={k.k} value={k.k}>{k.label}</option>)}
              </select>
            </label>
            {!needsModel ? (
              <label>Field
                <select value={sector} onChange={(e) => setSector(e.target.value)} data-testid="sector">
                  {Object.entries(SECTOR_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                </select>
              </label>
            ) : (
              <label>Model
                {model ? <span className="picked">{model.name} <button className="iconbtn" onClick={() => setModel(null)} aria-label="Change model">✕</button></span> : (
                  <>
                    <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search a model…" data-testid="model-q" />
                    {found.length ? <ul className="pick">{found.map((f) => <li key={f.id}><button data-pick={f.id} onClick={() => { setModel(f); setFound([]); }}>{f.name}</button></li>)}</ul> : null}
                  </>
                )}
              </label>
            )}
            {kind === "price_drop" ? <label>By at least <span className="num">{pct}%</span>
              <input type="range" min={5} max={80} step={5} value={pct} onChange={(e) => setPct(+e.target.value)} /></label> : null}
            <button className="btn primary" onClick={create} disabled={!token || (needsModel && !model)} data-testid="create">Create alert</button>
            {msg ? <p className="hint" role="status">{msg}</p> : null}
          </div>
          <header className="panel-h"><h2>Your alerts ({rules.length})</h2></header>
          <ul className="rules" data-testid="rules">
            {rules.map((r) => <li key={r.id}><BellRing size={15} aria-hidden /><span>{describe(r)}</span>
              <button className="iconbtn" onClick={() => remove(r.id)} aria-label="Delete alert"><Trash2 size={15} /></button></li>)}
            {!rules.length ? <li className="muted">No alerts yet.</li> : null}
          </ul>
        </section>
        <section className="panel">
          <header className="panel-h"><h2>Get them</h2></header>
          <div className="form">
            <div className="fact"><span className="k"><Rss size={13} /> Personal RSS feed (always on)</span>
              <div className="copyrow"><input readOnly value={feed} data-testid="rss" /><button className="btn" onClick={() => navigator.clipboard?.writeText(feed)}><Copy size={14} /> Copy</button></div></div>
            <div className="fact"><span className="k">Browser notifications (while a tab is open)</span>
              <button className="btn" onClick={async () => setNotify((await Notification.requestPermission()) === "granted")}>{notify ? "On" : "Turn on"}</button></div>
          </div>
          <header className="panel-h"><h2>Recent alerts</h2></header>
          <ol className="events" data-testid="hits">
            {hits.map((h) => <li key={h.rule_id + h.key} className="ev"><span className="etitle">{h.url ? <a href={h.url} target="_blank" rel="noreferrer">{h.title}</a> : h.title}</span><span className="src">{ago(h.ts)}</span></li>)}
            {!hits.length ? <li className="empty">Nothing yet. New matches appear here and in your feed.</li> : null}
          </ol>
        </section>
      </div>
    </>
  );
}
