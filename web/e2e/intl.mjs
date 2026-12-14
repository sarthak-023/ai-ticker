import { ab, check, done, js, open, pageErrors, until } from "./lib.mjs";

const pick = (code) => js(`(() => { const s = document.querySelector('[data-testid=lang]'); const set = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set;
  set.call(s, '${code}'); s.dispatchEvent(new Event('change', { bubbles: true })); return true; })()`);
open("/");
await until("!!document.querySelector('[data-testid=lang]')");
const expect = { hi: "बाज़ार", es: "Mercado", zh: "市场", pt: "Mercado", ar: "السوق", en: "Market" };
for (const [code, word] of Object.entries(expect)) {
  pick(code);
  const got = await until(`document.querySelector('.top nav a')?.textContent.includes(${JSON.stringify(word)})`, 5000);
  check(`navigation in ${code}`, got === true, js("document.querySelector('.top nav a')?.textContent"));
}
pick("ar");
check("Arabic switches the page to right-to-left", await until("document.documentElement.dir === 'rtl'", 3000) === true);
check("hero copy is translated", js("document.querySelector('.hero2 h1').textContent").includes("السوق"));
check("field names are translated", js("document.querySelector('[data-testid=heatmap] .tn').textContent") !== "Language models");
open("/");
check("choice is remembered after reload", await until("document.documentElement.lang === 'ar'", 5000) === true);
pick("en");
check("back to English, left-to-right", await until("document.documentElement.dir === 'ltr' && document.documentElement.lang === 'en'", 3000) === true);
const w = js("document.documentElement.scrollWidth <= window.innerWidth + 1");
check("no horizontal scroll", w === true);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
