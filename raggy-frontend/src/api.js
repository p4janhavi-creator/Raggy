import { retryAfterSeconds } from "./lib.js";

export const API_URL = (import.meta.env.VITE_API_URL || "http://localhost:8000").replace(/\/$/, "");

export class ApiError extends Error {
  constructor({ status = 0, code = "error", message = "", details, retryAfter = null }) {
    super(message);
    Object.assign(this, { status, code, details, retryAfter });
  }
}

async function request(path, { method = "GET", body, signal, timeoutMs = 90000 } = {}) {
  // Free hosts can need a minute to wake up, so the timeout is generous.
  const timeout = new AbortController();
  const timer = setTimeout(() => timeout.abort(), timeoutMs);
  const onAbort = () => timeout.abort();
  signal?.addEventListener("abort", onAbort);
  let res;
  try {
    res = await fetch(API_URL + path, {
      method,
      signal: timeout.signal,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    if (signal?.aborted) throw e;                       // the caller cancelled: let it through
    throw new ApiError({ code: e.name === "AbortError" ? "timeout" : "network", message: String(e.message || e) });
  } finally {
    clearTimeout(timer);
    signal?.removeEventListener("abort", onAbort);
  }
  let data = null;
  try { data = await res.json(); } catch { /* non-JSON body */ }
  if (!res.ok) {
    throw new ApiError({
      status: res.status,
      code: data?.error ?? "error",
      message: data?.message ?? `Request failed (${res.status})`,
      details: data?.details,
      retryAfter: retryAfterSeconds(res.headers.get("Retry-After"), data?.message),
    });
  }
  return data;
}

export function recommend(form, signal) {
  const body = {
    data_type: form.data_type, scale: form.scale, latency_need: form.latency_need,
    budget_tier: form.budget_tier, hosting: form.hosting, explain: form.explain,
  };
  const useCase = form.use_case.trim();
  if (useCase) body.use_case = useCase;
  return request("/recommend", { method: "POST", body, signal });
}

export function getPrecedent(id, signal) {
  return request(`/precedents/${id}`, { signal });
}
