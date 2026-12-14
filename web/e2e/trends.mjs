import { ab, check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/trends");
const series = await until("document.querySelectorAll('[data-testid=fields-chart] [data-series]').length");
check("field chart renders a series per field", series >= 6, `${series}`);
const bars = await until("document.querySelectorAll('[data-testid=race] .bars li').length");
check("race shows the top 10", bars === 10, `${bars}`);
const frames = js("+document.querySelector('[data-testid=race] input[type=range]').max + 1");
if (frames > 1) {
  ab("eval", "document.querySelector('[data-testid=race] input[type=range]').value; true");
  const t0 = js("document.querySelector('[data-testid=race-ts]').textContent");
  ab("click", "[data-testid=race-play]");
  const moved = await until(`document.querySelector('[data-testid=race-ts]').textContent !== ${JSON.stringify(t0)}`, 8000);
  check("race plays through moments", moved === true, `${frames} moments`);
  ab("click", "[data-testid=race-play]");
  const t1 = js("document.querySelector('[data-testid=race-ts]').textContent");
  await new Promise((r) => setTimeout(r, 2500));
  check("race can be paused", js("document.querySelector('[data-testid=race-ts]').textContent") === t1);
} else check("race needs at least 2 moments to play", false, "only 1 moment of history");
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
