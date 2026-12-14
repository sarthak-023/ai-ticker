// Shared look for share-preview images (1200x630): white card, gradient band, big title, one fact line.
export const size = { width: 1200, height: 630 };

export function OgCard({ eyebrow, title, line, chips = [] }: { eyebrow: string; title: string; line: string; chips?: string[] }) {
  return (
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", padding: 64,
      background: "linear-gradient(135deg, #eef2ff 0%, #ecfeff 55%, #f5f3ff 100%)", fontFamily: "sans-serif" }}>
      <div style={{ display: "flex", alignItems: "center", gap: 14, fontSize: 30, fontWeight: 700, color: "#0f172a" }}>
        <div style={{ width: 44, height: 44, borderRadius: 12, background: "linear-gradient(120deg,#6366f1,#0ea5e9,#a855f7)" }} />
        ai·ticker
        <div style={{ marginLeft: 16, fontSize: 22, color: "#4f46e5", background: "#fff", padding: "6px 16px", borderRadius: 999 }}>{eyebrow}</div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
        <div style={{ fontSize: title.length > 40 ? 58 : 76, fontWeight: 800, color: "#0f172a", lineHeight: 1.05 }}>{title}</div>
        <div style={{ fontSize: 30, color: "#475569", lineHeight: 1.35 }}>{line}</div>
      </div>
      <div style={{ display: "flex", gap: 12 }}>
        {chips.map((c) => <div key={c} style={{ fontSize: 24, background: "#fff", color: "#0f172a", padding: "8px 18px", borderRadius: 999, border: "1px solid #e2e8f0" }}>{c}</div>)}
        <div style={{ marginLeft: "auto", height: 10, width: 360, alignSelf: "center", borderRadius: 10, background: "linear-gradient(120deg,#6366f1,#0ea5e9,#a855f7)" }} />
      </div>
    </div>
  );
}
