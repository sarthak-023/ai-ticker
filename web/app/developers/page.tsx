import CopyCode from "@/components/CopyCode";

export const metadata = { title: "API and widget", description: "Embed the live AI ticker on your site, or read the data through the public API." };
const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "http://127.0.0.1:7111";
const API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:7110";

export default function Developers() {
  return (
    <>
      <section className="page-hero">
        <p className="eyebrow">For creators and developers</p>
        <h1>Put the AI market on your site</h1>
        <p className="lede">A live widget you can paste into any page, a read-only API with keys, and a ready-to-record video script for every day.</p>
      </section>
      <div className="grid">
        <section className="panel span6">
          <header className="panel-h"><h2>Embed widget</h2></header>
          <div className="form">
            <CopyCode label="Paste this into your page" code={`<iframe src="${SITE}/embed" width="360" height="520" style="border:0;border-radius:16px" title="ai-ticker live"></iframe>`} />
            <iframe src="/embed" width="100%" height="520" style={{ border: 0, borderRadius: 16 }} title="ai-ticker widget preview" />
          </div>
        </section>
        <section className="panel span6">
          <header className="panel-h"><h2>Public API</h2></header>
          <div className="form">
            <p className="muted">Send your key in the <code>X-API-Key</code> header. Default limit: 60 requests per minute per key (HTTP 429 past it).</p>
            <CopyCode label="Latest events" code={`curl -H "X-API-Key: YOUR_KEY" ${API}/v1/tape?limit=20`} />
            <CopyCode label="A leaderboard (top, gainers, new, talked)" code={`curl -H "X-API-Key: YOUR_KEY" ${API}/v1/boards/top?sector=video`} />
            <CopyCode label="One ticker with its history" code={`curl -H "X-API-Key: YOUR_KEY" ${API}/v1/tickers/or:openai/gpt-6.3-astra`} />
            <CopyCode label="Benchmark comparison" code={`curl -H "X-API-Key: YOUR_KEY" "${API}/v1/compare?ids=or:openai/gpt-6.3-astra,or:anthropic/claude-opus-5.5"`} />
            <p className="hint">Keys are issued by the site owner for now. Credit the original data sources shown on each page.</p>
          </div>
        </section>
      </div>
    </>
  );
}
