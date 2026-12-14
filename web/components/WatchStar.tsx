"use client";
import { useEffect, useState } from "react";

const KEY = "ai-ticker:watch";

export function readWatch(): string[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "[]");
  } catch {
    return [];
  }
}

function writeWatch(ids: string[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(ids));
    window.dispatchEvent(new Event("watch-change"));
  } catch {
    /* private mode: the star just won't persist */
  }
}

export default function WatchStar({ id }: { id: string }) {
  const [on, setOn] = useState(false);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    setReady(true);
    const sync = () => setOn(readWatch().includes(id));
    sync();
    window.addEventListener("watch-change", sync);
    return () => window.removeEventListener("watch-change", sync);
  }, [id]);
  return (
    <button
      className={`star ${on ? "on" : ""}`}
      aria-pressed={on}
      aria-label={on ? "Remove from watchlist" : "Add to watchlist"}
      data-watch={id}
      data-ready={ready ? "1" : undefined}
      onClick={() => {
        const ids = readWatch();
        writeWatch(on ? ids.filter((x) => x !== id) : [...ids, id]);
      }}
    >
      {on ? "★" : "☆"}
    </button>
  );
}
