import { CATEGORIES } from "../lib.js";

/** The six stages of a RAG stack as a track. A stage the precedent doesn't use shows as empty,
 *  so you can see at a glance what a stack includes and leaves out. */
export default function Pipeline({ stack }) {
  return (
    <ol className="pipeline">
      {CATEGORIES.map((c) => {
        const value = stack[c.key];
        return (
          <li key={c.key} className={value ? "slot" : "slot slot-empty"}>
            <span className="slot-label">{c.label}</span>
            <span className="slot-value">{value ?? "not used"}</span>
          </li>
        );
      })}
    </ol>
  );
}
