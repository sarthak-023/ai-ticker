"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { PUBLIC_API, tickerHref, type TapeEvent } from "@/lib/api";
import { ago, SOURCE_LABEL } from "@/lib/format";

const TYPE_LABEL: Record<TapeEvent["type"], string> = {
  release: "RELEASE", trend: "TRENDING", listing: "NEW LISTING", mention: "BUZZ", paper: "PAPER",
};

/** Live events: SSE from /stream, falling back to polling /tape every 20 s if the stream drops. */
function useTape(initial: TapeEvent[], limit: number) {
  const [events, setEvents] = useState(initial);
  const hadInitial = useRef(initial.length > 0);
  const [live, setLive] = useState<"connecting" | "live" | "polling">("connecting");
  const latest = useRef(initial[0]?.ts ?? null);
  useEffect(() => {
    let es: EventSource | null = null;
    let poll: ReturnType<typeof setInterval> | null = null;
    const add = (incoming: TapeEvent[]) =>
      setEvents((cur) => {
        const seen = new Set(cur.map((e) => e.id));
        const fresh = incoming.filter((e) => !seen.has(e.id));
        return fresh.length ? [...fresh, ...cur].slice(0, limit) : cur;
      });
    if (!hadInitial.current) {
      fetch(`${PUBLIC_API}/tape?limit=${limit}`).then((r) => r.json()).then((d) => add(d.events)).catch(() => {});
    }
    const startPolling = () => {
      setLive("polling");
      poll ??= setInterval(async () => {
        try {
          const q = latest.current ? `&since=${encodeURIComponent(latest.current)}` : "";
          const d = await (await fetch(`${PUBLIC_API}/tape?limit=${limit}${q}`)).json();
          if (d.events.length) latest.current = d.events[0].ts;
          add(d.events);
        } catch { /* keep trying */ }
      }, 20000);
    };
    const connect = () => {
      try {
        es = new EventSource(`${PUBLIC_API}/stream`);
        es.onopen = () => setLive("live");
        es.addEventListener("tape", (m) => add([JSON.parse((m as MessageEvent).data)]));
        es.onerror = () => { if (es?.readyState === EventSource.CLOSED) startPolling(); };
      } catch {
        startPolling();
      }
    };
    // A page kept in the back/forward cache must release its stream: browsers allow only ~6
    // connections per host over HTTP/1.1, and held streams would block every other request.
    const hide = () => { es?.close(); es = null; };
    const show = (e: PageTransitionEvent) => { if (e.persisted && !es) connect(); };
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", show);
    connect();
    return () => {
      es?.close();
      if (poll) clearInterval(poll);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", show);
    };
  }, [limit]);
  return { events, live };
}

export function TapeBar() {
  const { events, live } = useTape([], 24);
  return (
    <div className="tapebar" aria-label="Live AI tape">
      <span className={`livedot ${live}`} title={live}>{live === "live" ? "LIVE" : live === "polling" ? "POLL" : "…"}</span>
      <div className="marquee">
        <div className="track">
          {[...events, ...events].map((e, i) => (
            <span key={e.id + i} className={`tick t-${e.type}`}>
              <b>{TYPE_LABEL[e.type]}</b> {e.title}
            </span>
          ))}
        </div>
      </div>
    </div>
  );
}

export function TapeFeed({ initial }: { initial: TapeEvent[] }) {
  const { events, live } = useTape(initial, 40);
  return (
    <section className="panel feed" aria-live="polite">
      <header className="panel-h">
        <h2>Live tape</h2>
        <span className={`livedot ${live}`}>{live === "live" ? "● streaming" : live === "polling" ? "polling every 20 s" : "connecting…"}</span>
      </header>
      <ol className="events" data-testid="tape">
        {events.map((e) => (
          <li key={e.id} className={`ev t-${e.type}`} data-event={e.id}>
            <span className="etype">{TYPE_LABEL[e.type]}</span>
            <span className="etitle">
              {e.ticker_id ? <Link href={tickerHref(e.ticker_id)}>{e.title}</Link> : <a href={e.url} target="_blank" rel="noreferrer">{e.title}</a>}
            </span>
            <span className="src" title={e.ts}>{SOURCE_LABEL[e.source] ?? e.source} · {ago(e.ts)}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
