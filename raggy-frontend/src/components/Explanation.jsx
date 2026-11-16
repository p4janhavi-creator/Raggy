import { splitCitations } from "../lib.js";

export default function Explanation({ explanation, onCite }) {
  if (!explanation) return null;
  const known = new Map(explanation.citations.map((c) => [c.ref, c]));
  const fromAi = explanation.source === "llm";
  return (
    <section className="explain" aria-labelledby="explain-h">
      <h3 id="explain-h">Why these fit</h3>
      <p className={fromAi ? "trust trust-ai" : "trust trust-template"}>
        {fromAi ? "Written by AI, then checked against the sources below" : "Standard summary. The AI explanation isn't available right now"}
      </p>
      <p className="explain-text">
        {splitCitations(explanation.text).map((tok, i) => {
          if (tok.type === "text") return <span key={i}>{tok.value}</span>;
          const c = known.get(tok.n);
          if (!c) return <span key={i}>[{tok.n}]</span>;
          return (
            <button key={i} type="button" className="cite" onClick={() => onCite(tok.n)}
              aria-label={`Go to result ${tok.n}: ${c.title}`}>{tok.n}</button>
          );
        })}
      </p>
      {explanation.note && <p className="help">{explanation.note}</p>}
    </section>
  );
}
