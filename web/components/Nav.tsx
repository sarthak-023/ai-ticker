"use client";
import { BarChart3, Bell, BellRing, Building2, Compass, GitCompareArrows, LineChart, Star } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { Key } from "@/lib/i18n-dict";
import { useT } from "./I18n";

const LINKS = [
  { href: "/", label: "nav.market", icon: BarChart3 },
  { href: "/discover", label: "nav.discover", icon: Compass },
  { href: "/compare", label: "nav.compare", icon: GitCompareArrows },
  { href: "/labs", label: "nav.companies", icon: Building2 },
  { href: "/trends", label: "nav.trends", icon: LineChart },
  { href: "/alerts", label: "nav.alerts", icon: BellRing },
];
const ICONS = [
  { href: "/watchlist", label: "nav.watchlist", icon: Star },
  { href: "/digest/today", label: "nav.bell", icon: Bell },
];

/** Watchlist and the daily summary as compact icon buttons (keeps the main navigation short). */
export function IconLinks() {
  const t = useT();
  return (
    <div className="iconlinks">
      {ICONS.map(({ href, label, icon: I }) => <Link key={href} href={href} className="iconlink" aria-label={t(label as Key)} title={t(label as Key)}><I size={17} /></Link>)}
    </div>
  );
}

export default function Nav() {
  return <Links path={usePathname()} />;
}

/** Same links with no active state: the prerendered fallback before the URL is known. */
export function Links({ path = "" }: { path?: string }) {
  const t = useT();
  return (
    <nav aria-label="Main">
      {LINKS.map(({ href, label, icon: I }) => {
        const on = href === "/" ? path === "/" : path.startsWith(href.split("/").slice(0, 2).join("/"));
        return (
          <Link key={href} href={href} className={on ? "on" : ""} aria-current={on ? "page" : undefined}>
            <I size={15} aria-hidden />{t(label as Key)}
          </Link>
        );
      })}
    </nav>
  );
}
