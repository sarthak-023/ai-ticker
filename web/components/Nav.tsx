"use client";
import { BarChart3, Bell, Building2, Compass, GitCompareArrows, Star } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [
  { href: "/", label: "Market", icon: BarChart3 },
  { href: "/discover", label: "Discover", icon: Compass },
  { href: "/compare", label: "Compare", icon: GitCompareArrows },
  { href: "/labs", label: "Companies", icon: Building2 },
  { href: "/watchlist", label: "Watchlist", icon: Star },
  { href: "/digest/today", label: "Closing bell", icon: Bell },
];

export default function Nav() {
  return <Links path={usePathname()} />;
}

/** Same links with no active state: the prerendered fallback before the URL is known. */
export function Links({ path = "" }: { path?: string }) {
  return (
    <nav aria-label="Main">
      {LINKS.map(({ href, label, icon: I }) => {
        const on = href === "/" ? path === "/" : path.startsWith(href.split("/").slice(0, 2).join("/"));
        return (
          <Link key={href} href={href} className={on ? "on" : ""} aria-current={on ? "page" : undefined}>
            <I size={15} aria-hidden />{label}
          </Link>
        );
      })}
    </nav>
  );
}
