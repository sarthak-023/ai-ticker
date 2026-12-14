// An event inserted into the database while the page is open must appear on the tape without a reload.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { check, devDsn, done, js, open, pageErrors, until } from "./lib.mjs";

const BACKEND = fileURLToPath(new URL("../../backend", import.meta.url));
const PY = BACKEND + "/.venv/bin/python";

open("/");
await until("document.querySelector('.feed .livedot')?.textContent.includes('streaming')", 15000);
js("window.__marker = 'no-reload'");
const id = `e2e-live-${Date.now()}`;
execFileSync(PY, ["-c", `
import sys; sys.path.insert(0, sys.argv[3])
from datetime import datetime, timezone
from app.db import connect
from app import store
with connect(sys.argv[1]) as con:
    store.add_event(con, sys.argv[2], ticker_id=None, type="release", title="E2E live check: this row arrived over the stream",
                    source="rss", ts=datetime.now(timezone.utc))
    con.commit()
`, devDsn(), id, BACKEND], { stdio: "inherit" });
const t0 = Date.now();
const seen = await until(`!!document.querySelector('[data-event="${id}"]')`, 20000);
check("inserted event appears within 20 s", seen === true, `${((Date.now() - t0) / 1000).toFixed(1)} s`);
check("page was not reloaded", js("window.__marker") === "no-reload");
const errs = pageErrors();
check("0 page errors", errs.length === 0, errs.join("; "));
execFileSync(PY, ["-c", `
import sys; sys.path.insert(0, sys.argv[3])
from app.db import connect
with connect(sys.argv[1]) as con:
    con.execute("DELETE FROM events WHERE id = %s", (sys.argv[2],)); con.commit()
`, devDsn(), id, BACKEND]);
done();
