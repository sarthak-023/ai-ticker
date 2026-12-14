import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/");
const n = await until("document.querySelectorAll('table.lb [data-hype]').length");
check("hype badges on leaderboard rows", n > 0, `${n}`);
check("badges explain themselves (tooltip with evidence)", js("[...document.querySelectorAll('table.lb [data-hype]')].every(b => b.title.includes(':'))"));
check("momentum is also said in words", js("document.querySelectorAll('table.lb .heatword').length") > 0);
open("/t/or:anthropic/claude-opus-5.5");
await until("!!document.querySelector('.badges [data-hype]')");
check("ticker page shows the badge and its reason", js("document.querySelector('.badges')?.textContent.length || 0") > 10);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
