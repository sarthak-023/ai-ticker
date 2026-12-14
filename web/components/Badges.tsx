import { HYPE } from "@/lib/format";

/** Hype vs substance, with the evidence in the tooltip. */
export function HypeBadge({ hype, why }: { hype?: string | null; why?: string }) {
  if (!hype || !HYPE[hype]) return null;
  const h = HYPE[hype];
  return <span className={`hype ${h.cls}`} title={why ? `${h.label}: ${why}` : h.label} data-hype={hype}>{h.label}</span>;
}
