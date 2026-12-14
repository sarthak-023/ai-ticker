// Server- and client-side access to the ai-ticker API. Every value the API returns carries its source and time.
export const PUBLIC_API = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:7110";
const SERVER_API = process.env.API_URL ?? PUBLIC_API;

export type Ticker = {
  id: string; kind: string; sector: string; name: string; urls: Record<string, string>;
  oneliner: string; licence: string; is_open: boolean | null; first_seen: string;
  score: number | null; ch24: number | null; ch7: number | null; updated_at: string;
};
export type TapeEvent = {
  id: string; type: "release" | "trend" | "listing" | "mention" | "paper"; title: string; url: string;
  source: string; ts: string; ticker_id: string | null; ticker_name: string | null; sector: string | null;
};
export type Board = { board: string; sector: string | null; as_of: string | null; source: string; tickers: Ticker[] };
export type Sector = { sector: string; tickers: number; avg_score: number | null; avg_ch24: number | null; leader: string | null };
export type Series = Record<string, { source: string; points: [string, number][] }>;
export type TickerDetail = { ticker: Ticker; series: Series; events: TapeEvent[]; benchmarks: number };
export type Cell = { score: number; source: string; setting: string; detail: string; date: string | null; independent: boolean; others: number } | null;
export type CompareRow = { benchmark: string; unit: string; independent: boolean; lower_is_better: boolean; cells: Record<string, Cell>; best: string[]; coverage: number };
export type CompareData = { models: (Ticker & { kind: string })[]; groups: { category: string; rows: CompareRow[] }[]; credits: string[] };
export type Digest = { date: string; items: { title: string; ticker_id: string | null; sector: string | null; detail: string; url: string }[]; text: string };

export async function api<T>(path: string): Promise<T | null> {
  try {
    const r = await fetch(SERVER_API + path, { cache: "no-store" });
    if (!r.ok) return null;
    return (await r.json()) as T;
  } catch {
    return null;
  }
}

export const tickerHref = (id: string) => `/t/${id.split("/").map(encodeURIComponent).join("/")}`;
