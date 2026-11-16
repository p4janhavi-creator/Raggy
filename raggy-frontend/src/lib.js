// Pure helpers: no React, no network. Covered by lib.test.js.

export const CATEGORIES = [
  { key: "chunker", label: "Chunker", hint: "splits documents into pieces" },
  { key: "embedder", label: "Embedder", hint: "turns text into vectors" },
  { key: "vector_store", label: "Vector store", hint: "stores and searches the vectors" },
  { key: "retriever", label: "Retriever", hint: "decides which pieces to fetch" },
  { key: "reranker", label: "Reranker", hint: "re-orders what was fetched" },
  { key: "llm", label: "LLM", hint: "writes the final answer" },
];

export const FIELDS = [
  { name: "data_type", legend: "What are you searching?", options: [
    ["pdf_docs", "PDF documents"], ["web_pages", "Web pages"], ["code", "Code"],
    ["tabular", "Tables"], ["chat_logs", "Chat logs"], ["mixed", "Mixed"]] },
  { name: "scale", legend: "How much data?", options: [["small", "Small"], ["medium", "Medium"], ["large", "Large"]] },
  { name: "latency_need", legend: "How fast must answers be?", options: [
    ["realtime", "Real-time"], ["interactive", "Interactive"], ["batch", "Batch"]] },
  { name: "budget_tier", legend: "Budget", options: [["free", "Free"], ["low", "Low"], ["enterprise", "Enterprise"]] },
  { name: "hosting", legend: "Where will it run?", options: [["local", "Local"], ["cloud", "Cloud"], ["hybrid", "Hybrid"]] },
];

export const DEFAULTS = {
  data_type: "mixed", scale: "small", latency_need: "interactive",
  budget_tier: "free", hosting: "local", use_case: "", explain: true,
};

export const USE_CASE_MAX = 1000;

export const EVIDENCE = {
  reported_results: { label: "Measured results", tone: "good",
    help: "The source reports measured outcomes for this stack." },
  reference_implementation: { label: "Reference implementation", tone: "mid",
    help: "A documented, recommended stack with no measured outcomes." },
  self_described: { label: "Self-described", tone: "low",
    help: "A project describing its own stack, with no measured outcomes." },
};

export function evidenceInfo(level) {
  return EVIDENCE[level] ?? EVIDENCE.self_described;
}

/** Split explanation text into plain-text and [n] citation tokens. */
export function splitCitations(text) {
  const out = [];
  let last = 0;
  for (const m of text.matchAll(/\[(\d+)\]/g)) {
    if (m.index > last) out.push({ type: "text", value: text.slice(last, m.index) });
    out.push({ type: "cite", n: Number(m[1]) });
    last = m.index + m[0].length;
  }
  if (last < text.length) out.push({ type: "text", value: text.slice(last) });
  return out;
}

export function scorePercent(score) {
  return Math.round(Math.max(0, Math.min(1, score)) * 100);
}

export function hostname(url) {
  try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return url; }
}

export function isHttpUrl(url) {
  try { return ["http:", "https:"].includes(new URL(url).protocol); } catch { return false; }
}

/** Seconds from a Retry-After header, else from "Try again in 12s." in the message. */
export function retryAfterSeconds(headerValue, message = "") {
  const h = Number(headerValue);
  if (Number.isFinite(h) && h > 0) return Math.ceil(h);
  const m = /(\d+)\s*s\b/.exec(message);
  return m ? Number(m[1]) : null;
}

/** Turn an ApiError (or anything thrown) into { title, body, fields }. */
export function describeError(err) {
  const fields = {};
  switch (err?.code) {
    case "rate_limited": {
      const s = err.retryAfter;
      return { title: "Too many searches", fields,
        body: s ? `Wait ${s} second${s === 1 ? "" : "s"} and try again.` : "Wait a minute and try again." };
    }
    case "validation_error":
      for (const d of err.details ?? []) fields[d.field] = d.message;
      return { title: "Check your answers", fields,
        body: Object.keys(fields).length ? "Some fields were rejected by the server." : "The server rejected the request." };
    case "database_unavailable":
      return { title: "Database unavailable", body: "The server can't reach its database. Try again in a moment.", fields };
    case "network":
      return { title: "Can't reach the API", fields,
        body: "Check that the backend is running and that VITE_API_URL points to it." };
    case "timeout":
      return { title: "The server took too long", fields,
        body: "Free hosts can take up to a minute to wake up. Try again." };
    case "not_found":
      return { title: "Not found", body: err.message || "That item does not exist.", fields };
    default:
      return { title: "Something went wrong", fields,
        body: err?.message || "The server returned an unexpected error." };
  }
}

/** "#/precedent/12" -> { name: "precedent", id: 12 }; anything else -> home. */
export function parseRoute(hash) {
  const m = /^#\/precedent\/(\d+)$/.exec(hash || "");
  return m ? { name: "precedent", id: Number(m[1]) } : { name: "home" };
}

export function formatValue(v) {
  if (v === null || v === undefined) return "";
  if (typeof v === "object") return JSON.stringify(v, null, 2);
  return String(v);
}
