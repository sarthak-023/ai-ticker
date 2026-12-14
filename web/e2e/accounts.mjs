// Sync code: star in browser A, get the code, restore it in a fresh browser B; and vote.
import { execFileSync } from "node:child_process";
import { check, done, js, open, pageErrors, until, WEB } from "./lib.mjs";

const B = (code) => execFileSync("agent-browser", ["eval", code], { env: { ...process.env, AGENT_BROWSER_SESSION: "aiticker-e2e-b" }, encoding: "utf8" }).trim();
const Bopen = (p) => { execFileSync("agent-browser", ["open", WEB + p], { env: { ...process.env, AGENT_BROWSER_SESSION: "aiticker-e2e-b" } }); };

open("/");
js("localStorage.removeItem('ai-ticker:device'); localStorage.setItem('ai-ticker:watch', JSON.stringify(['or:anthropic/claude-opus-5.5'])); true");
open("/account");
await until("!!document.querySelector('[data-testid=make]')");
js("document.querySelector('[data-testid=make]').click(); true");
const code = await until("localStorage.getItem('ai-ticker:device') || ''", 10000);
check("a sync code is issued", code.length > 10);
await new Promise((r) => setTimeout(r, 1000));

Bopen("/account");
await new Promise((r) => setTimeout(r, 2500));
B("localStorage.clear(); true");
Bopen("/account");
await new Promise((r) => setTimeout(r, 2500));
B(`(() => { const i = document.querySelector('[data-testid=restore-input]'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, ${JSON.stringify(code)});
  i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
await new Promise((r) => setTimeout(r, 300));
B("document.querySelector('[data-testid=restore]').click(); true");
await new Promise((r) => setTimeout(r, 2500));
const msg = JSON.parse(B("JSON.stringify(document.querySelector('[data-testid=restore-msg]')?.textContent || '')"));
const watch = JSON.parse(JSON.parse(B("JSON.stringify(localStorage.getItem('ai-ticker:watch'))")) || "[]");
check("restoring the code in a fresh browser brings the watchlist", watch.includes("or:anthropic/claude-opus-5.5"), msg);
execFileSync("agent-browser", ["close"], { env: { ...process.env, AGENT_BROWSER_SESSION: "aiticker-e2e-b" } });

open("/t/or:anthropic/claude-opus-5.5");
await until("!!document.querySelector('[data-testid=votes]')");
const up0 = +js("document.querySelector('[data-vote=up]').textContent");
js("document.querySelector('[data-vote=up]').click(); true");
const pressed = await until("document.querySelector('[data-vote=up]').getAttribute('aria-pressed') === 'true'", 8000);
check("voting works and shows your vote", pressed === true);
js("document.querySelector('[data-vote=up]').click(); true");
await new Promise((r) => setTimeout(r, 1500));
check("a second click does not add a second vote", +js("document.querySelector('[data-vote=up]').textContent") <= up0 + 1);
js("localStorage.removeItem('ai-ticker:watch'); true");
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
