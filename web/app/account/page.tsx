"use client";
import { Copy, KeyRound, RotateCcw } from "lucide-react";
import { useEffect, useState } from "react";
import { writeWatch } from "@/components/WatchStar";
import { PUBLIC_API } from "@/lib/api";
import { deviceToken, setDeviceToken } from "@/lib/device";

export default function Account() {
  const [code, setCode] = useState("");
  const [shown, setShown] = useState(false);
  const [input, setInput] = useState("");
  const [msg, setMsg] = useState("");
  useEffect(() => { try { setCode(localStorage.getItem("ai-ticker:device") ?? ""); } catch {} }, []);
  const make = async () => {
    const t = await deviceToken(); setCode(t); setShown(true);
    let ids: string[] = []; try { ids = JSON.parse(localStorage.getItem("ai-ticker:watch") ?? "[]"); } catch {}
    writeWatch(ids);                                   // upload the current watchlist under the new code
  };
  const restore = async () => {
    setMsg("");
    const r = await fetch(`${PUBLIC_API}/devices/sync`, { headers: { "X-Device-Token": input.trim() } });
    if (!r.ok) { setMsg("That code was not found. Check it and try again."); return; }
    const d = await r.json();
    setDeviceToken(input.trim()); setCode(input.trim());
    writeWatch(d.watch, false);
    setMsg(`Restored: ${d.watch.length} watched item${d.watch.length === 1 ? "" : "s"} and ${d.alerts} alert${d.alerts === 1 ? "" : "s"}.`);
  };
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">Sync</p>
        <h1>Use your watchlist on any device</h1>
        <p className="lede">No account, no email. Get a private sync code here, then enter it on your phone or another computer. Anyone with the code can see and change your watchlist and alerts, so keep it to yourself.</p>
      </section>
      <div className="grid">
        <section className="panel span6" data-testid="sync-get">
          <header className="panel-h"><h2><KeyRound size={15} className="h-ic" /> Your sync code</h2></header>
          <div className="form">
            {code ? (
              <>
                <div className="copyrow"><input readOnly value={shown ? code : "•".repeat(Math.min(code.length, 24))} data-testid="code" aria-label="Sync code" />
                  <button className="btn" onClick={() => setShown(!shown)}>{shown ? "Hide" : "Show"}</button>
                  <button className="btn" onClick={() => navigator.clipboard?.writeText(code)}><Copy size={14} /> Copy</button></div>
                <p className="hint">Your watchlist is saved under this code whenever you star something.</p>
              </>
            ) : <button className="btn primary" onClick={make} data-testid="make">Get my sync code</button>}
          </div>
        </section>
        <section className="panel span6" data-testid="sync-restore">
          <header className="panel-h"><h2><RotateCcw size={15} className="h-ic" /> Restore on this device</h2></header>
          <div className="form">
            <label>Enter a sync code<input value={input} onChange={(e) => setInput(e.target.value)} placeholder="Paste your code" data-testid="restore-input" /></label>
            <button className="btn primary" onClick={restore} disabled={input.trim().length < 10} data-testid="restore">Restore</button>
            {msg ? <p className="hint" role="status" data-testid="restore-msg">{msg}</p> : null}
          </div>
        </section>
      </div>
    </>
  );
}
