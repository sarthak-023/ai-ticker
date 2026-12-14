import { check, done, js, open, pageErrors, until } from "./lib.mjs";

for (const [path, expect] of [["/t/or:anthropic/claude-opus-5.5", "api"], ["/t/hf:Qwen/Qwen4-35B-A3B", null]]) {
  open(path);
  const ok = await until("!!document.querySelector('[data-testid=tryit]')");
  check(`try-it panel shows: ${path}`, ok === true);
  const cost = js("document.querySelector('[data-testid=cost]')?.textContent || ''");
  check("cost is stated in words", cost.length > 15, cost.slice(0, 70));
  const v = js("document.querySelector('[data-testid=licence]')?.textContent || ''");
  check("licence verdict shown", v.length > 1, v);
  if (expect === "api") check("closed model says to use the API", v === "Via API");
  const cmds = js("document.querySelectorAll('[data-testid=tryit] .code').length");
  check("a copyable command is offered", cmds >= 1, `${cmds}`);
  check("copy buttons are present", js("[...document.querySelectorAll('[data-testid=tryit] .code-h button')].length") === cmds);
}
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
done();
