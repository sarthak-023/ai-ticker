import type { MetadataRoute } from "next";
import { connection } from "next/server";
import { api, tickerHref, type Board, type Lab } from "@/lib/api";

const SITE = process.env.NEXT_PUBLIC_SITE_URL ?? "http://127.0.0.1:7111";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  await connection();
  const [top, labs] = await Promise.all([api<Board>("/boards/top?limit=100"), api<{ labs: Lab[] }>("/labs")]);
  const fixed = ["/", "/discover", "/compare", "/labs", "/digest/today", "/status"].map((p) => ({ url: SITE + p, changeFrequency: "hourly" as const, priority: p === "/" ? 1 : 0.7 }));
  const tickers = (top?.tickers ?? []).map((t) => ({ url: SITE + tickerHref(t.id), lastModified: t.updated_at, changeFrequency: "daily" as const, priority: 0.6 }));
  const labPages = (labs?.labs ?? []).map((l) => ({ url: `${SITE}/labs/${l.key}`, changeFrequency: "daily" as const, priority: 0.5 }));
  return [...fixed, ...tickers, ...labPages];
}
