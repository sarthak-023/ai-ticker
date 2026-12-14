"use client";
import { Mail } from "lucide-react";
import { useState } from "react";
import { PUBLIC_API } from "@/lib/api";

export default function Subscribe() {
  const [email, setEmail] = useState("");
  const [msg, setMsg] = useState("");
  return (
    <form className="subscribe" data-testid="subscribe" onSubmit={async (e) => {
      e.preventDefault();
      const r = await fetch(`${PUBLIC_API}/subscribe`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email }) });
      const d = await r.json();
      setMsg(!r.ok ? d.detail : d.status === "confirm-sent" ? "Check your inbox to confirm." : d.note);
    }}>
      <Mail size={18} aria-hidden />
      <input type="email" required placeholder="you@example.com" value={email} onChange={(e) => setEmail(e.target.value)} aria-label="Email for the weekly newsletter" />
      <button className="btn primary" type="submit">Get the weekly</button>
      {msg ? <p className="hint" role="status">{msg}</p> : null}
    </form>
  );
}
