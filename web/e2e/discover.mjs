import { ab, check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/discover");
const cards = await until("document.querySelectorAll('[data-testid=collections] .ccard').length");
check("ready-made lists shown", cards >= 5, `${cards}`);
ab("fill", ".finder input", "clone my voice");
ab("click", ".finder button[type=submit]");
const n = await until("document.querySelectorAll('[data-testid=results] .rlist li').length", 15000);
check("a request returns a shortlist", n > 0, `${n} results`);
check("each result explains why it is there", js("[...document.querySelectorAll('[data-testid=results] .reason')].every(r => r.textContent.length > 3)"));
check("shows what we understood", js("document.querySelector('.understood')?.textContent || ''").includes("Audio"));
open("/discover?c=best-for-coding");
const col = await until("document.querySelectorAll('[data-testid=collection] .rlist li').length", 10000);
check("a list opens with items", col > 0, `${col}`);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
