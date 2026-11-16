import { CATEGORIES } from "../lib.js";

export default function Intro() {
  return (
    <div className="intro">
      <h2>Start from what real projects built</h2>
      <p>
        Answer the questions on the left. You get stacks that projects have already built and
        published, ranked by how well they fit, each with a link to its source. The AI only explains
        those stacks. It never makes one up.
      </p>
      <h3>What's in a stack</h3>
      <ol className="legend-list">
        {CATEGORIES.map((c) => (
          <li key={c.key}><strong>{c.label}</strong> {c.hint}</li>
        ))}
      </ol>
    </div>
  );
}
