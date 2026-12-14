"use client";
import Link from "next/link";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { EVENT_ICON } from "./icons";
import type { Key } from "@/lib/i18n-dict";
import { useT } from "./I18n";
import { PUBLIC_API, tickerHref, type TapeEvent } from "@/lib/api";
import { ago, SOURCE_LABEL } from "@/lib/format";

const TYPE_LABEL: Record<TapeEvent["type"], string> = {
  release: "RELEASE", trend: "TRENDING", listing: "NEW LISTING", mention: "BUZZ", paper: "PAPER", price: "PRICE",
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

const FILTERS: { key: TapeEvent["type"] | "all"; label: string }[] = [
  { key: "all", label: "Everything" }, { key: "release", label: "Releases" }, { key: "listing", label: "New listings" },
  { key: "trend", label: "Trending" }, { key: "paper", label: "Papers" }, { key: "mention", label: "Buzz" }, { key: "price", label: "Prices" },
];

export function TapeFeed({ initial }: { initial: TapeEvent[] }) {
  const { events, live } = useTape(initial, 60);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]["key"]>("all");
  const reduce = useReducedMotion();
  const t = useT();
  const shown = (filter === "all" ? events : events.filter((e) => e.type === filter)).slice(0, 40);
  return (
    <section className="panel feed" aria-live="polite">
      <header className="panel-h">
        <h2>{t("feed.title")}</h2>
        <span className={`livedot ${live}`}><i className="pulse" aria-hidden />{live === "live" ? <span data-live="streaming">{t("feed.streaming")}</span> : live === "polling" ? "polling every 20 s" : "connecting…"}</span>
      </header>
      <div className="filters" role="tablist" aria-label="Filter the tape">
        {FILTERS.map((f) => {
          const I = f.key === "all" ? null : EVENT_ICON[f.key];
          return (
            <button key={f.key} role="tab" aria-selected={filter === f.key} className={`fchip ${filter === f.key ? "on" : ""}`} onClick={() => setFilter(f.key)}>
              {I ? <I size={13} aria-hidden /> : null}{t(`f.${f.key}` as Key)}
            </button>
          );
        })}
      </div>
      <ol className="events" data-testid="tape">
        <AnimatePresence initial={false}>
          {shown.map((e) => {
            const I = EVENT_ICON[e.type];
            return (
              <motion.li key={e.id} layout={!reduce} className={`ev t-${e.type}`} data-event={e.id}
                initial={reduce ? false : { opacity: 0, x: -16, backgroundColor: "rgba(34,211,238,0.18)" }}
                animate={{ opacity: 1, x: 0, backgroundColor: "rgba(34,211,238,0)" }} exit={{ opacity: 0 }}
                transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}>
                <span className="etype"><I size={13} aria-hidden />{TYPE_LABEL[e.type]}</span>
                <span className="etitle">
                  {e.ticker_id ? <Link href={tickerHref(e.ticker_id)}>{e.title}</Link> : <a href={e.url} target="_blank" rel="noreferrer">{e.title}</a>}
                </span>
                <span className="src" title={e.ts}>{SOURCE_LABEL[e.source] ?? e.source} · {ago(e.ts)}</span>
              </motion.li>
            );
          })}
        </AnimatePresence>
        {!shown.length ? <li className="muted pad">Nothing of this kind in the last events.</li> : null}
      </ol>
    </section>
  );
}
