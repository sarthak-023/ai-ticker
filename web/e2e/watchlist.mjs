import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/search?q=claude opus");
const n = await until("document.querySelectorAll('section.board tbody tr').length");
check("search finds tickers", n > 0, `${n} results`);
const id = js("document.querySelector('section.board [data-watch]')?.dataset.watch || ''");
js("localStorage.removeItem('ai-ticker:watch'); true");
js(`document.querySelector('[data-watch="${id}"]').click(); true`);
await until(`document.querySelector('[data-watch="${id}"]').getAttribute('aria-pressed') === 'true'`, 5000);
open("/search?q=claude opus");
const kept = await until(`document.querySelector('[data-watch="${id}"]')?.getAttribute('aria-pressed') === 'true'`, 10000);
check("star survives a reload", kept === true, id);
open("/watchlist");
const listed = await until(`!!document.querySelector('[data-watch="${id}"]')`, 10000);
check("watchlist page lists the starred ticker", listed === true);
js("localStorage.removeItem('ai-ticker:watch'); true");
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
