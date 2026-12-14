import { ab, check, done, js, open, pageErrors, until } from "./lib.mjs";

const ids = ["or:anthropic/claude-opus-5.5", "or:openai/gpt-6.3-astra", "or:google/gemini-4-carbon"];
open("/compare?ids=" + ids.map(encodeURIComponent).join(","));
await until("!!document.querySelector('[data-testid=calculator]')");
const setNum = (sel, v) => js(`(() => { const i = document.querySelector('${sel}'); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, '${v}');
  i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()`);
setNum("[data-testid=calc-in]", "20"); setNum("[data-testid=calc-out]", "5");
await new Promise((r) => setTimeout(r, 500));
// read each model's prices from the table and recompute: cost = 20 * in + 5 * out
const rows = js(`JSON.stringify([...document.querySelectorAll('[data-testid=calculator] li')].map(li => ({ id: li.dataset.model, cost: +li.dataset.cost })))`);
const table = js(`JSON.stringify(Object.fromEntries(${JSON.stringify(ids)}.map(id => {
  const col = [...document.querySelectorAll('[data-testid=compare] thead th')].findIndex(th => th.querySelector('a')?.getAttribute('href')?.includes(encodeURIComponent(id.split('/')[1]).replace(/%2E/g,'.')) || th.querySelector('a')?.href.endsWith(id.split(':')[1]));
  const val = (name) => { const tr = document.querySelector('[data-testid=compare] tr[data-row="' + name + '"]'); const td = tr?.children[col]; return td ? +td.querySelector('.num').textContent.replace(/[$,]/g, '') : null; };
  return [id, { pin: val('Price · input ($ per M tokens)'), pout: val('Price · output ($ per M tokens)') }];
})))`);
const R = JSON.parse(rows), P = JSON.parse(table);
check("one cost per priced model", R.length === ids.length, `${R.length}`);
const ok = R.every((r) => P[r.id] && Math.abs(r.cost - (20 * P[r.id].pin + 5 * P[r.id].pout)) < 0.01);
check("monthly cost = input × price_in + output × price_out", ok, R.map((r) => `${r.id.split("/")[1]} $${r.cost}`).join(", "));
const cheapest = js("document.querySelector('[data-testid=calculator] li.cheapest')?.dataset.model");
check("cheapest is marked", cheapest === R.reduce((a, b) => (a.cost <= b.cost ? a : b)).id, cheapest);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
