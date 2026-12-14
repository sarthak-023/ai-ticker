import { ImageResponse } from "next/og";
import { connection } from "next/server";
import { api, type Digest } from "@/lib/api";
import { OgCard, size as S } from "@/lib/og";

export const size = S;
export const contentType = "image/png";
export const alt = "ai-ticker closing bell";

export default async function Image({ params }: { params: Promise<{ day: string }> }) {
  await connection();
  const { day } = await params;
  const d = await api<Digest>(`/digest/${encodeURIComponent(day)}`);
  const first = d?.items[0]?.title ?? "The day in AI";
  return new ImageResponse(<OgCard eyebrow={`Closing bell · ${d?.date ?? day}`} title={first.slice(0, 80)} line={d?.text ?? "The day's biggest moves in AI, with sources."} chips={["Top 10 moves", "Sources included"]} />, size);
}
