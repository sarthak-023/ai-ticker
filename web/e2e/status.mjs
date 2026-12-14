import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/status");
const n = await until("document.querySelectorAll('[data-testid=status] tbody tr').length");
check("status lists every source", n >= 6, `${n}`);
check("each source has a freshness state", js("[...document.querySelectorAll('[data-testid=status] tbody tr')].every(r => r.querySelector('.state'))"));
open("/review");
const r = await until("!!document.querySelector('[data-testid=review]')");
check("review page lists unmatched names", r === true && js("document.querySelectorAll('[data-testid=review] tbody tr').length") > 0);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
