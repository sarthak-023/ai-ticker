"use client";
import { animate, motion, useInView, useReducedMotion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { cn } from "@/lib/utils";

/** Fade + rise into view once. Children keep their own layout; reduced motion shows them at once. */
export function Reveal({ children, delay = 0, className }: { children: ReactNode; delay?: number; className?: string }) {
  const reduce = useReducedMotion();
  return (
    <motion.div className={className} initial={reduce ? false : { opacity: 0, y: 14 }} whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }} transition={{ duration: 0.45, delay, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </motion.div>
  );
}

/** Counts up to a number the first time it scrolls into view. */
export function CountUp({ value, digits = 0, prefix = "", className }: { value: number; digits?: number; prefix?: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const inView = useInView(ref, { once: true });
  const reduce = useReducedMotion();
  const [shown, setShown] = useState(reduce ? value : 0);
  useEffect(() => {
    if (!inView || reduce) { setShown(value); return; }
    const c = animate(0, value, { duration: 0.9, ease: "easeOut", onUpdate: setShown });
    return () => c.stop();
  }, [inView, value, reduce]);
  return <span ref={ref} className={cn("num", className)}>{prefix}{shown.toFixed(digits)}</span>;
}

/** A panel with a soft light that follows the pointer (CSS variables, no re-renders). */
export function Spotlight({ children, className, as: Tag = "section", ...rest }: { children: ReactNode; className?: string; as?: "section" | "div" } & Record<string, unknown>) {
  const ref = useRef<HTMLElement>(null);
  return (
    <Tag ref={ref as never} className={cn("spot", className)} {...rest}
      onPointerMove={(e: React.PointerEvent<HTMLElement>) => {
        const r = ref.current!.getBoundingClientRect();
        ref.current!.style.setProperty("--x", `${e.clientX - r.left}px`);
        ref.current!.style.setProperty("--y", `${e.clientY - r.top}px`);
      }}>
      {children}
    </Tag>
  );
}
