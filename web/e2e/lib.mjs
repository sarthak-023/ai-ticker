// Tiny browser-check helpers over the agent-browser CLI (system Chrome). No test-framework dependency.
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

export const WEB = process.env.WEB_URL ?? "http://127.0.0.1:7111";
const env = { ...process.env, AGENT_BROWSER_SESSION: process.env.AGENT_BROWSER_SESSION ?? "aiticker-e2e" };

export function ab(...args) {
  return execFileSync("agent-browser", args, { env, encoding: "utf8", timeout: 60000 }).trim();
}
export function js(code) {
  const out = ab("eval", code);
  try { return JSON.parse(out); } catch { return out; }
}
export function open(path, waitMs = 2500) {
  try { ab("console", "--clear"); ab("errors", "--clear"); } catch {}
  ab("open", WEB + path);
  ab("wait", String(waitMs));
}
export async function until(code, timeoutMs = 20000, every = 500) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeoutMs) {
    const v = js(code);
    if (v) return v;
    await new Promise((r) => setTimeout(r, every));
  }
  return js(code);
}
let failed = 0;
export function check(name, ok, detail = "") {
  console.log(`${ok ? "PASS" : "FAIL"} ${name}${detail ? " — " + detail : ""}`);
  if (!ok) failed++;
}
export function pageErrors() {
  // uncaught page errors + console messages logged at error level
  const e = ab("errors");
  const c = ab("console");
  return [...(e ? e.split("\n") : []), ...(c ? c.split("\n").filter((l) => /\berror\b/i.test(l)) : [])].filter(Boolean);
}
export function done() {
  try { ab("errors", "--clear"); } catch {}
  if (failed) { console.log(`${failed} check(s) failed`); process.exit(1); }
  console.log("all checks passed");
}
export function devDsn() {
  if (process.env.DEV_DATABASE_URL) return process.env.DEV_DATABASE_URL;
  const line = readFileSync(new URL("../../.env.test", import.meta.url), "utf8").split("\n").find((l) => l.startsWith("DEV_DATABASE_URL="));
  return line?.split("=").slice(1).join("=");
}
