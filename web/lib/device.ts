// The anonymous device token: owns alerts, votes and the sync code. Created on first need, kept in this browser.
import { PUBLIC_API } from "./api";

const KEY = "ai-ticker:device";

export async function deviceToken(): Promise<string> {
  try {
    const t = localStorage.getItem(KEY);
    if (t) return t;
  } catch {}
  const r = await fetch(`${PUBLIC_API}/devices`, { method: "POST" });
  const { token } = await r.json();
  try { localStorage.setItem(KEY, token); } catch {}
  return token;
}

export function setDeviceToken(t: string) {
  try { localStorage.setItem(KEY, t); } catch {}
}
