import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";
import Nav, { Links } from "@/components/Nav";
import Search from "@/components/Search";
import { TapeBar } from "@/components/Tape";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
const mono = JetBrains_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ai-ticker — the live market for AI",
  description: "What's moving in AI right now: models, tools, open-source repos and papers, priced by real traction, with every number sourced.",
};
export const viewport: Viewport = { themeColor: "#ffffff", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body>
        <header className="top">
          <Link href="/" className="logo" aria-label="ai-ticker home">ai<span>·</span>ticker</Link>
          <Suspense fallback={<Links />}><Nav /></Suspense>
          <Search />
        </header>
        <TapeBar />
        <main>{children}</main>
        <footer className="foot">
          <div className="foot-in">
            <div>
              <p className="logo">ai<span>·</span>ticker</p>
              <p>A live, sourced overview of what is moving in AI: models, tools, open-source projects and research, from public data.</p>
            </div>
            <div>
              <h3>Data sources</h3>
              <p>Hugging Face · GitHub · Hacker News · arXiv (via Hugging Face daily papers) · AI lab blogs · OpenRouter · Reddit</p>
              <p>Benchmarks: <a href="https://artificialanalysis.ai/" target="_blank" rel="noreferrer">Artificial Analysis</a> (via OpenRouter) ·{" "}
                <a href="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset" target="_blank" rel="noreferrer">Arena</a> ·{" "}
                <a href="https://epoch.ai/benchmarks" target="_blank" rel="noreferrer">Epoch AI, &lsquo;Capabilities &amp; benchmarking&rsquo;</a>{" "}
                (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC-BY 4.0</a>) · Design Arena (via OpenRouter) ·
                self-reported scores from model authors on Hugging Face.</p>
            </div>
            <div>
              <h3>About the numbers</h3>
              <p>Momentum is computed by ai-ticker from public signals. It measures attention, not quality, and is not financial or purchasing advice.
                Times are shown relative to now; hover a source tag for the exact UTC time.</p>
            </div>
          </div>
        </footer>
      </body>
    </html>
  );
}
