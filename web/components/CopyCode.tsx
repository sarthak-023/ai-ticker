"use client";
import { Check, Copy } from "lucide-react";
import { useState } from "react";

export default function CopyCode({ code, label }: { code: string; label: string }) {
  const [done, setDone] = useState(false);
  return (
    <div className="code">
      <div className="code-h"><span>{label}</span>
        <button className="iconbtn" aria-label={`Copy: ${label}`} onClick={() => { navigator.clipboard?.writeText(code).then(() => { setDone(true); setTimeout(() => setDone(false), 1500); }).catch(() => {}); }}>
          {done ? <><Check size={14} /> Copied</> : <><Copy size={14} /> Copy</>}
        </button>
      </div>
      <pre><code>{code}</code></pre>
    </div>
  );
}
