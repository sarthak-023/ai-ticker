"use client";
import { Globe } from "lucide-react";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { DICT, LOCALES, type Key, type Locale } from "@/lib/i18n-dict";

const KEY = "ai-ticker:lang";
const Ctx = createContext<{ lang: Locale; setLang: (l: Locale) => void }>({ lang: "en", setLang: () => {} });

function apply(lang: Locale) {
  const meta = LOCALES.find((l) => l.code === lang);
  document.documentElement.lang = lang;
  document.documentElement.dir = meta && "rtl" in meta && meta.rtl ? "rtl" : "ltr";
}

/** The chosen language lives in this browser. First render is English (matches the server), then it switches. */
export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Locale>("en");
  useEffect(() => {
    let saved: string | null = null;
    try { saved = localStorage.getItem(KEY); } catch {}
    const guess = (saved || navigator.language.slice(0, 2)) as Locale;
    const l = DICT[guess] ? guess : "en";
    setLangState(l); apply(l);
  }, []);
  const setLang = (l: Locale) => { setLangState(l); apply(l); try { localStorage.setItem(KEY, l); } catch {} };
  return <Ctx.Provider value={{ lang, setLang }}>{children}</Ctx.Provider>;
}

export function useT() {
  const { lang } = useContext(Ctx);
  return (k: Key) => DICT[lang]?.[k] ?? DICT.en[k] ?? k;
}
export function useLang() { return useContext(Ctx); }

/** Translated text, usable from server components. */
export function T({ k }: { k: Key }) {
  return <>{useT()(k)}</>;
}

export function LangSwitcher() {
  const { lang, setLang } = useLang();
  const t = useT();
  return (
    <label className="langsw" title={t("lang")}>
      <Globe size={15} aria-hidden />
      <select aria-label={t("lang")} value={lang} onChange={(e) => setLang(e.target.value as Locale)} data-testid="lang">
        {LOCALES.map((l) => <option key={l.code} value={l.code}>{l.name}</option>)}
      </select>
    </label>
  );
}
