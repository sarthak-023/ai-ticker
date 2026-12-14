"use client";
import { BarChart3, Bell, Building2, Compass, GitCompareArrows, Star } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { Key } from "@/lib/i18n-dict";
import { useT } from "./I18n";

const LINKS = [
  { href: "/", label: "nav.market", icon: BarChart3 },
  { href: "/discover", label: "nav.discover", icon: Compass },
  { href: "/compare", label: "nav.compare", icon: GitCompareArrows },
  { href: "/labs", label: "nav.companies", icon: Building2 },
  { href: "/watchlist", label: "nav.watchlist", icon: Star },
  { href: "/digest/today", label: "nav.bell", icon: Bell },
];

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
