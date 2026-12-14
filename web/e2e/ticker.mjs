import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/t/or:anthropic/claude-opus-5.5");
await until("!!document.querySelector('[data-testid=numbers]')");
const line = js("document.querySelector('[data-testid=oneliner]')?.textContent || ''");
check("one-liner shown", line.length > 10 && !line.startsWith("No description"), line.slice(0, 80));
check("an SVG chart is drawn", js("document.querySelectorAll('svg.spark').length") >= 1);
const unsourced = js("[...document.querySelectorAll('[data-testid=numbers] > div')].filter(d => !d.querySelector('.src')).length");
check("every number box has a source/time badge", unsourced === 0);
const peers = js("document.querySelectorAll('[data-testid=peers] tbody tr').length");
check(">= 3 peers in the strip (plus this model)", peers >= 4, `${peers - 1} peers`);
const cells = js("[...document.querySelectorAll('[data-testid=peers] td.cell')].filter(td => !td.querySelector('.src') && !td.querySelector('.nr')).length");
check("every peer value has a source badge or says not reported", cells === 0);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
