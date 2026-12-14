import { ImageResponse } from "next/og";
import { OgCard, size as S } from "@/lib/og";

export const size = S;
export const contentType = "image/png";
export const alt = "ai-ticker: the live market for AI";

export default function Image() {
  return new ImageResponse(<OgCard eyebrow="Live" title="The live market for AI" line="New models, tools, open-source projects and research, ranked by real traction, with every number sourced." chips={["Models", "Tools", "Repos", "Papers"]} />, size);
}
