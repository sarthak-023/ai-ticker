import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import Search from "@/components/Search";
import { TapeBar } from "@/components/Tape";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
const mono = JetBrains_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "ai-ticker — the live market for AI",
  description: "What's moving in AI right now: models, tools, open-source repos and papers, priced by real traction, with every number sourced.",
};
export const viewport: Viewport = { themeColor: "#07090d", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body>
        <header className="top">
          <Link href="/" className="logo" aria-label="ai-ticker home">ai<span>·</span>ticker</Link>
          <nav aria-label="Main">
            <Link href="/">Market</Link>
            <Link href="/compare">Compare</Link>
            <Link href="/watchlist">Watchlist</Link>
            <Link href="/digest/today">Closing bell</Link>
          </nav>
          <Search />
        </header>
        <TapeBar />
        <main>{children}</main>
        <footer className="foot">
          <p>
            Momentum is computed by ai-ticker from public signals (GitHub stars, Hugging Face downloads and likes, Hacker News,
            Reddit, paper upvotes). It measures attention, not quality, and is not advice.
          </p>
          <p className="credits">
            Benchmark data: <a href="https://artificialanalysis.ai/" target="_blank" rel="noreferrer">Artificial Analysis</a> (via OpenRouter) ·{" "}
            <a href="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset" target="_blank" rel="noreferrer">Arena</a> ·{" "}
            <a href="https://epoch.ai/benchmarks" target="_blank" rel="noreferrer">Epoch AI, &lsquo;Capabilities &amp; benchmarking&rsquo;</a>{" "}
            (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC-BY 4.0</a>) · Design Arena (via OpenRouter) ·
            prices from <a href="https://openrouter.ai/models" target="_blank" rel="noreferrer">OpenRouter</a> · self-reported scores from model authors on Hugging Face.
          </p>
        </footer>
      </body>
    </html>
  );
}
