import { ab, check, done, js, open, pageErrors } from "./lib.mjs";

ab("set", "viewport", "390", "844");
const pages = ["/", "/t/or:anthropic/claude-opus-5.5", "/compare", "/search?q=qwen", "/watchlist", "/digest/today", "/discover", "/labs", "/labs/openai",
  "/trends", "/alerts", "/account", "/developers", "/weekly/latest", "/status", "/digest/today/script"];
for (const p of pages) {
  open(p, 3500);
  const w = js("document.documentElement.scrollWidth");
  check(`no horizontal scroll at 390 px: ${p}`, w <= 391, `scrollWidth ${w}`);
}
open("/");
const foot = js("document.querySelector('footer').innerText");
check("footer credits AA with a link", foot.includes("Artificial Analysis") && js("!!document.querySelector('footer a[href^=\"https://artificialanalysis.ai\"]')"));
check("footer credits Epoch (CC-BY)", foot.includes("Epoch AI") && foot.includes("CC-BY"));
check("footer credits Arena", foot.includes("Arena"));
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
ab("set", "viewport", "1440", "1000");
done();
