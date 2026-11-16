import { useEffect, useState } from "react";
import { getPrecedent } from "../api.js";
import { describeError, evidenceInfo, formatValue, hostname, isHttpUrl } from "../lib.js";
import ErrorBanner from "./ErrorBanner.jsx";
import Pipeline from "./Pipeline.jsx";

const PROFILE = [
  ["data_type", "Data"], ["scale", "Scale"], ["latency_need", "Speed"], ["budget_tier", "Budget"], ["hosting", "Hosting"],
];

export default function PrecedentPage({ id }) {
  const [state, setState] = useState({ status: "loading" });

  useEffect(() => {
    const ctrl = new AbortController();
    setState({ status: "loading" });
    getPrecedent(id, ctrl.signal)
      .then((p) => { setState({ status: "ok", p }); document.title = `${p.title} · Raggy AI Architect`; })
      .catch((e) => { if (!ctrl.signal.aborted) setState({ status: "error", error: describeError(e) }); });
    return () => { ctrl.abort(); document.title = "Raggy AI Architect"; };
  }, [id]);

  const back = <a className="back" href="#/">Back to results</a>;
  if (state.status === "loading") return <div className="precedent">{back}<p role="status">Loading…</p></div>;
  if (state.status === "error") return <div className="precedent">{back}<ErrorBanner error={state.error} /></div>;

  const { p } = state;
  const ev = evidenceInfo(p.evidence_level);
  const results = Object.entries(p.results ?? {}).filter(([k]) => k !== "evidence_level");
  return (
    <article className="precedent">
      {back}
      <h2>{p.title}</h2>
      <p className="match-meta"><span className={`badge badge-${ev.tone}`} title={ev.help}>{ev.label}</span></p>
      <p className="use-case">{p.use_case}</p>
      <Pipeline stack={p.stack} />
      <dl className="profile">
        {PROFILE.map(([k, label]) => <div key={k}><dt>{label}</dt><dd>{String(p[k]).replace("_", " ")}</dd></div>)}
      </dl>
      {results.length > 0 && (
        <section>
          <h3>Reported results</h3>
          <dl className="results-list">
            {results.map(([k, v]) => <div key={k}><dt>{k.replace(/_/g, " ")}</dt><dd><pre>{formatValue(v)}</pre></dd></div>)}
          </dl>
        </section>
      )}
      {isHttpUrl(p.source_url) && (
        <p><a href={p.source_url} target="_blank" rel="noopener noreferrer">Read the source ({hostname(p.source_url)})</a>
          <span className="subtle"> · {p.source_type}</span></p>
      )}
    </article>
  );
}
