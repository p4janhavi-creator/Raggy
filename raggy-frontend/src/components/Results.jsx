import { useState } from "react";
import { FIELDS } from "../lib.js";
import Explanation from "./Explanation.jsx";
import MatchCard from "./MatchCard.jsx";

function requirementsSentence(req) {
  const label = (name) => FIELDS.find((f) => f.name === name)?.options.find(([v]) => v === req[name])?.[1]?.toLowerCase() ?? req[name];
  return `${label("data_type")} data, ${label("scale")} scale, ${label("latency_need")} speed, ${label("budget_tier")} budget, ${label("hosting")} hosting`;
}

export default function Results({ data, headingRef }) {
  const [flash, setFlash] = useState(null);

  function goTo(n) {
    const el = document.getElementById(`match-${n}`);
    if (!el) return;
    el.scrollIntoView({ block: "start", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    el.focus({ preventScroll: true });
    setFlash(n);
    setTimeout(() => setFlash((cur) => (cur === n ? null : cur)), 1600);
  }

  const count = data.matches.length;
  return (
    <div className="results">
      <h2 ref={headingRef} tabIndex={-1}>
        {count === 0 ? "No stacks fit" : `${count} stack${count === 1 ? "" : "s"} that fit`}
      </h2>
      <p className="subtle">For {requirementsSentence(data.requirements)}.</p>

      {data.note && <div className="banner banner-info" role="status"><p>{data.note}</p></div>}
      {data.notices.map((n) => <div key={n} className="banner banner-info" role="status"><p>{n}</p></div>)}

      <Explanation explanation={data.explanation} onCite={goTo} />

      <div className="matches">
        {data.matches.map((m, i) => (
          <MatchCard key={m.precedent_id} match={m} rank={i + 1} highlighted={flash === i + 1} />
        ))}
      </div>

      {data.excluded.length > 0 && (
        <details className="excluded">
          <summary>Ruled out ({data.excluded.length})</summary>
          <ul>
            {data.excluded.map((e) => (
              <li key={e.precedent_id}><strong>{e.title}</strong><span>{e.reason}</span></li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
