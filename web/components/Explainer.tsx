"use client";
import { AnimatePresence, motion } from "motion/react";
import { Activity, BadgeCheck, Sparkles, TrendingUp, X } from "lucide-react";
import { useEffect, useState } from "react";

const KEY = "ai-ticker:explainer-hidden";
const CARDS = [
  { icon: Activity, title: "Momentum", text: "How fast something is gaining attention right now: new stars, downloads, likes and mentions, compared with others in the same field. Higher = hotter. It measures attention, not quality." },
  { icon: TrendingUp, title: "24h change", text: "How much the momentum moved since yesterday. Green is rising, red is cooling down." },
  { icon: Sparkles, title: "New listing", text: "The first time a model, tool or repo breaks into the top 10 of its field, like an IPO." },
  { icon: BadgeCheck, title: "Every number is sourced", text: "The small dashed tag next to a number says where it came from and when. Hover it for the exact time." },
];

/** "How to read this page", shown until dismissed (remembered in this browser). */
export default function Explainer() {
  const [open, setOpen] = useState(false);
  useEffect(() => {
    try { setOpen(localStorage.getItem(KEY) !== "1"); } catch { setOpen(true); }
  }, []);
  const close = () => { setOpen(false); try { localStorage.setItem(KEY, "1"); } catch {} };
  return (
    <>
      <AnimatePresence initial={false}>
        {open && (
          <motion.section className="explainer" aria-label="How to read this page"
            initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: "auto" }} exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.35, ease: [0.22, 1, 0.36, 1] }}>
            <div className="explainer-h">
              <h2>How to read this page</h2>
              <button onClick={close} className="ghost" aria-label="Hide the guide"><X size={16} /> Got it</button>
            </div>
            <div className="explainer-grid">
              {CARDS.map((c, i) => (
                <motion.div key={c.title} className="ex-card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: 0.08 * i + 0.1, duration: 0.4 }}>
                  <c.icon size={18} className="ex-ic" aria-hidden />
                  <b>{c.title}</b>
                  <p>{c.text}</p>
                </motion.div>
              ))}
            </div>
          </motion.section>
        )}
      </AnimatePresence>
      {!open && <button className="ghost guide-btn" onClick={() => setOpen(true)}>How do I read this?</button>}
    </>
  );
}
