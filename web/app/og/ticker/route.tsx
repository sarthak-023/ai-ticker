import { ImageResponse } from "next/og";
import { connection, type NextRequest } from "next/server";
import { api, type TickerDetail } from "@/lib/api";
import { heat, SECTOR_LABEL } from "@/lib/format";
import { OgCard, size } from "@/lib/og";

/** Share preview for a ticker: /og/ticker?id=or:openai/gpt-6 (ticker ids contain slashes, so not a path segment). */
export async function GET(req: NextRequest) {
  await connection();
  const id = req.nextUrl.searchParams.get("id") ?? "";
  const d = id ? await api<TickerDetail>(`/tickers/${id}`) : null;
  const t = d?.ticker;
  const name = t ? (t.name.includes(": ") ? t.name.split(": ").slice(1).join(": ") : t.name) : "AI ticker";
  const line = (t?.oneliner || "Live momentum, benchmarks and how to try it.").slice(0, 150);
  const chips = t ? [SECTOR_LABEL[t.sector] ?? t.sector, `Momentum: ${heat(t.score).word}`] : [];
  return new ImageResponse(<OgCard eyebrow="AI ticker" title={name.slice(0, 70)} line={line} chips={chips} />, size);
}
