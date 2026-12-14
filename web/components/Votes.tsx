"use client";
import { ThumbsDown, ThumbsUp } from "lucide-react";
import { useEffect, useState } from "react";
import { PUBLIC_API } from "@/lib/api";
import { deviceToken } from "@/lib/device";

/** One vote per browser per ticker; changing your mind replaces your vote. */
export default function Votes({ id }: { id: string }) {
  const [v, setV] = useState({ up: 0, down: 0, mine: 0 });
  const load = (tok = "") => fetch(`${PUBLIC_API}/tickers/${id}/votes?token=${tok}`).then((r) => r.json()).then(setV).catch(() => {});
  useEffect(() => { let tok = ""; try { tok = localStorage.getItem("ai-ticker:device") ?? ""; } catch {} load(tok); }, [id]); // eslint-disable-line
  const cast = async (value: 1 | -1) => {
    const token = await deviceToken();
    await fetch(`${PUBLIC_API}/votes`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token, ticker_id: id, value }) });
    load(token);
  };
  return (
    <span className="votes" data-testid="votes">
      <span className="muted small">Useful?</span>
      <button className={v.mine === 1 ? "vote on" : "vote"} onClick={() => cast(1)} aria-pressed={v.mine === 1} data-vote="up"><ThumbsUp size={14} /> {v.up}</button>
      <button className={v.mine === -1 ? "vote on down" : "vote"} onClick={() => cast(-1)} aria-pressed={v.mine === -1} data-vote="down"><ThumbsDown size={14} /> {v.down}</button>
    </span>
  );
}
