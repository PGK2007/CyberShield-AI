function esc(s: string) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

export default function HighlightedText({ text, phrases }: { text: string; phrases: string[] }) {
  const list = Array.from(new Set(phrases.filter((p) => p.trim().length > 1))).sort((a, b) => b.length - a.length);
  if (!list.length) return <p className="whitespace-pre-wrap break-words text-slate-800">{text}</p>;
  const rx = new RegExp(`(${list.map(esc).join("|")})`, "gi");
  const lower = new Set(list.map((p) => p.toLowerCase()));
  return (
    <p className="whitespace-pre-wrap break-words leading-relaxed text-slate-800">
      {text.split(rx).map((part, i) =>
        lower.has(part.toLowerCase())
          ? <mark key={i} className="rounded bg-red-100 px-0.5 text-red-800 underline decoration-red-600 decoration-wavy">{part}</mark>
          : <span key={i}>{part}</span>)}
    </p>
  );
}
