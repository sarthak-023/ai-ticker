import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/");
const ev = await until("document.querySelectorAll('[data-testid=tape] .ev').length >= 10 && document.querySelectorAll('[data-testid=tape] .ev').length");
check("tape shows >= 10 events", ev >= 10, `${ev}`);
const boards = js("[...document.querySelectorAll('section.board')].map(s => s.dataset.board)");
check("boards render (top, gainers, new listings, talked)", boards.length >= 3, boards.join(" | "));
const tiles = js("document.querySelectorAll('[data-testid=heatmap] .tile').length");
check("heatmap has >= 6 sectors", tiles >= 6, `${tiles}`);
const unsourced = js("[...document.querySelectorAll('section.board')].filter(s => !s.querySelector('.src')).length");
check("every board shows its source + time", unsourced === 0);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
