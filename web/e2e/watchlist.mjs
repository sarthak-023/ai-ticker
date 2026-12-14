import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/search?q=claude opus");
const n = await until("document.querySelectorAll('section.board tbody tr').length");
check("search finds tickers", n > 0, `${n} results`);
js("localStorage.removeItem('ai-ticker:watch'); true");
open("/search?q=claude opus");
await until("!!document.querySelector('section.board [data-watch][data-ready]')");   // hydrated: clicks now work
const id = js("document.querySelector('section.board [data-watch]')?.dataset.watch || ''");
js(`document.querySelector('[data-watch="${id}"]').click(); true`);
const pressed = await until(`document.querySelector('[data-watch="${id}"]').getAttribute('aria-pressed') === 'true'`, 5000);
check("star toggles on", pressed === true);
open("/search?q=claude opus");
const kept = await until(`document.querySelector('[data-watch="${id}"]')?.getAttribute('aria-pressed') === 'true'`, 10000);
check("star survives a reload", kept === true, id);
open("/watchlist");
const listed = await until(`!!document.querySelector('[data-watch="${id}"]')`, 10000);
check("watchlist page lists the starred ticker", listed === true,
  listed === true ? "" : js("location.pathname + ' | ' + localStorage.getItem('ai-ticker:watch') + ' | ' + document.querySelector('main').innerText.slice(0, 160)"));
js("localStorage.removeItem('ai-ticker:watch'); true");
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
