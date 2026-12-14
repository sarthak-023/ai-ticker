import { check, done, js, open, pageErrors, until, WEB } from "./lib.mjs";

open("/digest/today");
const n = await until("document.querySelectorAll('[data-testid=digest] li').length");
check("/digest/today renders 10 items", n === 10, `${n}`);
const api = js("document.querySelector('a[href$=\"/digest.rss\"]').href");
const xml = await (await fetch(api)).text();
const items = (xml.match(/<item>/g) || []).length;
check("RSS feed is RSS 2.0 with items", xml.startsWith("<?xml") && xml.includes('<rss version="2.0">') && items > 0, `${items} items`);
check("RSS well-formed (balanced item tags)", items === (xml.match(/<\/item>/g) || []).length);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
