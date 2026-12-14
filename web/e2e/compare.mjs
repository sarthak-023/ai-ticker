import { ab, check, done, js, open, pageErrors, until } from "./lib.mjs";

const ids = ["or:anthropic/claude-opus-5.5", "or:openai/gpt-6.3-astra", "hf:Qwen/Qwen4-35B-A3B"];
open("/compare?ids=" + ids.map(encodeURIComponent).join(","));
await until("!!document.querySelector('[data-testid=compare] table')");
check("3 models in the table", js("document.querySelectorAll('[data-testid=compare] thead th').length") === 4);
const cats = js("[...document.querySelectorAll('[data-testid=compare] tr.cat')].map(r => r.textContent)");
check("rows are grouped (>= 2 groups)", cats.length >= 2, cats.join(", "));
check("gaps say 'not reported'", js("document.querySelectorAll('[data-testid=compare] .nr').length") > 0);
const bare = js("[...document.querySelectorAll('[data-testid=compare] td.cell')].filter(td => !td.querySelector('.nr') && !td.querySelector('.src')).length");
check("every value has a source badge", bare === 0);
check("best per row highlighted", js("document.querySelectorAll('[data-testid=compare] td.best').length") > 0);
check("self-reported rows labelled", js("document.querySelectorAll('[data-testid=compare] .selfrep').length") > 0);
// add a model with the picker
ab("fill", ".picker input", "gemini 4 carbon");
const hit = await until("document.querySelector('[data-add]')?.dataset.add || ''", 10000);
check("picker finds a model", !!hit, hit);
if (hit) {
  ab("click", `[data-add="${hit}"]`);
  const n = await until("document.querySelectorAll('[data-testid=compare] thead th').length === 5", 15000);
  check("picked model is added as a column", n === true);
}
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
