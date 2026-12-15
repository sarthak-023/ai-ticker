// Live chart: lines + labels + legend; hover shows values with the source; a new score appears without a reload.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { check, devDsn, done, js, open, pageErrors, until } from "./lib.mjs";

const BACKEND = fileURLToPath(new URL("../../backend", import.meta.url));
const py = (code, ...args) => execFileSync(BACKEND + "/.venv/bin/python", ["-c", `import sys; sys.path.insert(0, ${JSON.stringify(BACKEND)})\n` + code, ...args], { encoding: "utf8" }).trim();

open("/");
const n = await until("document.querySelectorAll('[data-testid=livechart] [data-line]').length");
check("one line per top model", n >= 3, `${n} models`);
check("each model is labelled at its latest value", js("document.querySelectorAll('[data-testid=livechart] .lc-label').length") === n);
check("legend lists the models", js("document.querySelectorAll('[data-testid=livechart] [data-legend]').length") === n);

js(`(() => { const s = document.querySelector('.lc-svg'); const r = s.getBoundingClientRect();
  s.dispatchEvent(new PointerEvent('pointermove', { bubbles: true, clientX: r.left + r.width * 0.5, clientY: r.top + r.height * 0.5 })); return true; })()`);
const tip = await until("document.querySelector('[data-testid=lc-tip]')?.textContent || ''", 3000);
check("hovering shows values with time and source", tip.includes("UTC") && tip.includes("Source:"), tip.slice(0, 60));

const first = js("document.querySelector('[data-testid=livechart] [data-legend]').dataset.legend");
js(`document.querySelector('[data-legend="${first}"]').click(); true`);
check("legend click hides a line", await until(`!document.querySelector('[data-line="${first}"]')`, 3000) === true);
js(`document.querySelector('[data-legend="${first}"]').click(); true`);

const before = js(`document.querySelector('[data-line="${first}"] .lc-val')?.textContent`);
const target = (parseFloat(before) + 0.77).toFixed(2);
js("window.__marker = 'no-reload'; true");
py(`from datetime import datetime, timezone
from app.db import connect
from app import store
with connect(sys.argv[1]) as c:
    store.add_signal(c, sys.argv[2], "ai-ticker", "score", float(sys.argv[3]), datetime.now(timezone.utc)); c.commit()`, devDsn(), first, target);
const t0 = Date.now();
const moved = await until(`document.querySelector('[data-line="${first}"] .lc-val')?.textContent === ${JSON.stringify(target)}`, 45000, 1000);
check("a new score appears on the chart without a reload", moved === true && js("window.__marker") === "no-reload", `${before} → ${target} in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
py(`from app.db import connect
with connect(sys.argv[1]) as c:
    c.execute("DELETE FROM signals WHERE ticker_id=%s AND metric='score' AND value=%s", (sys.argv[2], float(sys.argv[3]))); c.commit()`, devDsn(), first, target);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
