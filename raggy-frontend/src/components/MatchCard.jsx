import { evidenceInfo, hostname, isHttpUrl, scorePercent } from "../lib.js";
import Pipeline from "./Pipeline.jsx";

const BREAKDOWN_LABELS = {
  data_type: "Data type", scale: "Scale", latency: "Latency", budget: "Budget",
  similarity: "Similarity to your description", evidence: "Evidence weight", warning_penalty: "Warning penalty",
};

export default function MatchCard({ match, rank, highlighted }) {
  const ev = evidenceInfo(match.evidence_level);
  const pct = scorePercent(match.score);
  return (
    <article id={`match-${rank}`} tabIndex={-1} className={highlighted ? "match is-highlighted" : "match"}
      aria-labelledby={`match-${rank}-title`}>
      <header className="match-head">
        <span className="rank" aria-hidden="true">{rank}</span>
        <h3 id={`match-${rank}-title`}>{match.title}</h3>
      </header>

      <div className="match-meta">
        <span className={`badge badge-${ev.tone}`} title={ev.help}>{ev.label}</span>
        <span className="score">
          <span className="score-bar" role="img" aria-label={`${pct}% match`}><span style={{ width: `${pct}%` }} /></span>
          <span className="score-num">{pct}% match</span>
        </span>
      </div>

      <Pipeline stack={match.stack} />

      {match.warnings.length > 0 && (
        <ul className="warnings">
          {match.warnings.map((w) => (
            <li key={w.rule_id}><strong>{w.severity === "block" ? "Blocker: " : "Watch out: "}</strong>{w.message}</li>
          ))}
        </ul>
      )}

      <footer className="match-foot">
        {isHttpUrl(match.source_url) && (
          <a href={match.source_url} target="_blank" rel="noopener noreferrer">Read the source ({hostname(match.source_url)})</a>
        )}
        {typeof match.precedent_id === "number" && <a href={`#/precedent/${match.precedent_id}`}>Project details</a>}
      </footer>

      <details className="how">
        <summary>How it scored</summary>
        <dl>
          {Object.entries(match.breakdown).map(([k, v]) => (
            <div key={k}><dt>{BREAKDOWN_LABELS[k] ?? k}</dt><dd>{Number(v).toFixed(2)}</dd></div>
          ))}
        </dl>
      </details>
    </article>
  );
}
