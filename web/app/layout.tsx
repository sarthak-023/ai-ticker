import type { Metadata, Viewport } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import Link from "next/link";
import { Suspense } from "react";
import Nav, { IconLinks, Links } from "@/components/Nav";
import Search from "@/components/Search";
import { LangProvider, LangSwitcher, T } from "@/components/I18n";
import { TapeBar } from "@/components/Tape";
import "./globals.css";

const sans = Inter({ variable: "--font-sans", subsets: ["latin"] });
const mono = JetBrains_Mono({ variable: "--font-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "http://127.0.0.1:7111"),
  title: { default: "ai-ticker — the live market for AI", template: "%s · ai-ticker" },
  description: "What's moving in AI right now: models, tools, open-source repos and papers, priced by real traction, with every number sourced.",
};
export const viewport: Viewport = { themeColor: "#ffffff", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${sans.variable} ${mono.variable}`}>
      <body>
        <LangProvider>
        <header className="top">
          <Link href="/" className="logo" aria-label="ai-ticker home">ai<span>·</span>ticker</Link>
          <Suspense fallback={<Links />}><Nav /></Suspense>
          <Search />
          <IconLinks />
          <LangSwitcher />
        </header>
        <TapeBar />
        <main>{children}</main>
        <footer className="foot">
          <div className="foot-in">
            <div>
              <p className="logo">ai<span>·</span>ticker</p>
              <p><T k="foot.about" /></p>
              <p><a href="/developers">API &amp; widget</a> · <a href="/weekly/latest">Weekly newsletter</a> · <a href="/account">Sync devices</a> · <a href="/status">Data status</a></p>
            </div>
            <div>
              <h3><T k="foot.sources" /></h3>
              <p>Hugging Face · GitHub · Hacker News · arXiv (via Hugging Face daily papers) · AI lab blogs · OpenRouter · Reddit</p>
              <p>Benchmarks: <a href="https://artificialanalysis.ai/" target="_blank" rel="noreferrer">Artificial Analysis</a> (via OpenRouter) ·{" "}
                <a href="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset" target="_blank" rel="noreferrer">Arena</a> ·{" "}
                <a href="https://epoch.ai/benchmarks" target="_blank" rel="noreferrer">Epoch AI, &lsquo;Capabilities &amp; benchmarking&rsquo;</a>{" "}
                (<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer">CC-BY 4.0</a>) · Design Arena (via OpenRouter) ·
                self-reported scores from model authors on Hugging Face.</p>
            </div>
            <div>
              <h3><T k="foot.numbers" /></h3>
              <p><T k="foot.numbers.t" /></p>
            </div>
          </div>
        </footer>
        </LangProvider>
      </body>
    </html>
  );
}
