import Link from "next/link";
import { connection } from "next/server";
import { Suspense } from "react";
import CopyCode from "@/components/CopyCode";
import { api } from "@/lib/api";

export const metadata = { title: "Video script", description: "Today's AI news as a ready-to-record script, with sources." };

export default function Page({ params }: PageProps<"/digest/[day]/script">) {
  return <Suspense fallback={<div className="skeleton" />}><Script params={params} /></Suspense>;
}

async function Script({ params }: { params: PageProps<"/digest/[day]/script">["params"] }) {
  await connection();
  const { day } = await params;
  const s = await api<{ script: string; writer: string }>(`/digest/${encodeURIComponent(day)}/script`);
  return (
    <>
      <section className="page-hero">
        <p className="muted small"><Link href={`/digest/${day}`}>Closing bell</Link> / script</p>
        <h1>Video script</h1>
        <p className="lede">The day&rsquo;s top moves as a script you can record. Every story keeps its source line. {s?.writer === "claude" ? "Polished by Claude." : "Template version (add an Anthropic key for a polished one)."}</p>
      </section>
      {s ? <section className="panel" data-testid="script"><div className="form"><CopyCode label="Script" code={s.script} /></div></section> : <p className="panel pad">No digest for that day.</p>}
    </>
  );
}
