"use client";
import { useEffect, useState } from "react";
import { PUBLIC_API } from "@/lib/api";
import { useLang } from "./I18n";

/** The one-line description in the reader's language when a translation exists; English otherwise. */
export default function Oneliner({ id, text }: { id: string; text: string }) {
  const { lang } = useLang();
  const [shown, setShown] = useState(text);
  useEffect(() => {
    if (lang === "en") { setShown(text); return; }
    fetch(`${PUBLIC_API}/tickers/${id}/oneliner?lang=${lang}`).then((r) => r.json()).then((d) => setShown(d.text || text)).catch(() => {});
  }, [lang, id, text]);
  return <>{shown}</>;
}
