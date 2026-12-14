import { check, done, js, open, pageErrors, until } from "./lib.mjs";

open("/labs");
const n = await until("document.querySelectorAll('[data-testid=labs] .ccard').length");
check("companies index lists labs", n >= 5, `${n}`);
open("/labs/openai");
const tl = await until("document.querySelectorAll('[data-testid=timeline] li').length");
check("OpenAI timeline renders", tl > 0, `${tl} entries`);
check("model list renders", js("document.querySelectorAll('section.board tbody tr').length") > 0);
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
