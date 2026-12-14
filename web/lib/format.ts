export const SECTOR_LABEL: Record<string, string> = {
  llm: "Language models", image: "Image", video: "Video", audio: "Audio & voice", code: "Code",
  agents: "Agents", robotics: "Robotics", datasets: "Datasets", research: "Research papers",
  tools: "Tools & apps", other: "Other",
};
export const SOURCE_LABEL: Record<string, string> = {
  hf: "Hugging Face", github: "GitHub", hn: "Hacker News", reddit: "Reddit", rss: "Lab blog",
  hf_papers: "HF daily papers", openrouter: "OpenRouter", "ai-ticker": "ai-ticker", aa: "Artificial Analysis",
  design_arena: "Design Arena", arena: "Arena", epoch: "Epoch AI",
};
export const METRIC_LABEL: Record<string, string> = {
  score: "Momentum", stars: "GitHub stars", downloads: "HF downloads", likes: "HF likes",
  trend_rank: "HF trending rank", trending_score: "HF trending score", hn_points: "HN points",
  reddit_score: "Reddit upvotes", upvotes: "Paper upvotes", forks: "Forks", open_issues: "Open issues",
  price_in: "Input $ / M tokens", price_out: "Output $ / M tokens", context: "Context window",
};

export function symbol(name: string) {
  const last = name.includes(": ") ? name.split(": ").pop()! : name.split("/").pop()!;
  return last.replace(/[^a-zA-Z0-9.]/g, "").toUpperCase().slice(0, 14) || "—";
}

export function signed(x: number | null | undefined, digits = 2) {
  if (x === null || x === undefined) return "—";
  return (x > 0 ? "+" : x < 0 ? "−" : "±") + Math.abs(x).toFixed(digits);
}

export function compact(x: number | null | undefined) {
  if (x === null || x === undefined) return "—";
  return Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 }).format(x);
}

export function ago(iso: string | null | undefined, now = Date.now()) {
  if (!iso) return "—";
  if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) return iso;          // a date (e.g. when a benchmark was measured), not a moment
  const s = Math.max(0, (now - new Date(iso).getTime()) / 1000);
  if (s < 60) return `${Math.floor(s)}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}

export function utc(iso: string | null | undefined) {
  if (!iso) return "—";
  return new Date(iso).toISOString().replace("T", " ").slice(0, 16) + " UTC";
}

export function fmt(x: number) {
  return Math.abs(x) >= 1000 ? Math.round(x).toLocaleString("en") : Number.isInteger(x) ? String(x) : x.toFixed(x < 1 ? 3 : 1);
}

/** Momentum in words, so a number like 2.4 means something to a newcomer. */
export function heat(score: number | null | undefined): { word: string; cls: string } {
  if (score == null) return { word: "No data", cls: "h-none" };
  if (score >= 2) return { word: "Very hot", cls: "h-vhot" };
  if (score >= 1) return { word: "Hot", cls: "h-hot" };
  if (score >= 0) return { word: "Warm", cls: "h-warm" };
  return { word: "Cooling", cls: "h-cool" };
}
export const HYPE: Record<string, { label: string; cls: string }> = {
  proven: { label: "Proven", cls: "hy-proven" }, promising: { label: "Promising", cls: "hy-promising" },
  talk: { label: "All talk", cls: "hy-talk" }, new: { label: "Too new", cls: "hy-new" },
};
