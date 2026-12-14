// Share previews, sitemap and page metadata (fetch-level checks: what a crawler or chat app sees).
import { check, done, WEB } from "./lib.mjs";

const get = async (p) => { const r = await fetch(WEB + p); return { r, ct: r.headers.get("content-type") || "", buf: Buffer.from(await r.arrayBuffer()) }; };
const isPng = (b) => b.length > 1000 && b[0] === 0x89 && b.toString("ascii", 1, 4) === "PNG";

const site = await get("/opengraph-image");
check("site preview image is a PNG", site.r.ok && isPng(site.buf), `${site.buf.length} bytes`);
const og = await get("/og/ticker?id=" + encodeURIComponent("or:anthropic/claude-opus-5.5"));
check("ticker preview image is a PNG", og.r.ok && isPng(og.buf), `${og.buf.length} bytes`);
const dg = await get("/digest/today/opengraph-image");
check("digest preview image is a PNG", dg.r.ok && isPng(dg.buf), `${dg.buf.length} bytes`);
const sm = await get("/sitemap.xml");
const urls = (sm.buf.toString().match(/<loc>/g) || []).length;
check("sitemap lists pages and tickers", sm.r.ok && urls > 20, `${urls} urls`);
check("robots.txt points to the sitemap", (await get("/robots.txt")).buf.toString().includes("sitemap.xml"));
const html = (await get("/t/or:anthropic/claude-opus-5.5")).buf.toString();
check("ticker page has its own title", /<title>Claude Opus 5\.5 · ai-ticker<\/title>/.test(html));
check("ticker page has a description", /<meta name="description" content="[^"]{20,}/.test(html));
check("ticker page points to its preview image", html.includes('property="og:image"') && html.includes("/og/ticker?id="));
for (const p of ["/", "/discover", "/compare", "/labs"]) {
  const h = (await get(p)).buf.toString();
  check(`title + description on ${p}`, /<title>[^<]{5,}<\/title>/.test(h) && /<meta name="description"/.test(h));
}
done();
