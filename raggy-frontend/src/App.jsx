import { useCallback, useEffect, useRef, useState } from "react";
import { recommend } from "./api.js";
import ErrorBanner from "./components/ErrorBanner.jsx";
import Intro from "./components/Intro.jsx";
import PrecedentPage from "./components/PrecedentPage.jsx";
import RequirementsForm from "./components/RequirementsForm.jsx";
import Results from "./components/Results.jsx";
import { DEFAULTS, describeError, parseRoute } from "./lib.js";

const STORE_KEY = "raggy.form.v1";

function loadForm() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORE_KEY) || "null");
    if (saved && typeof saved === "object") return { ...DEFAULTS, ...saved };
  } catch { /* storage blocked or corrupt: use defaults */ }
  return DEFAULTS;
}

export default function App() {
  const [form, setForm] = useState(loadForm);
  const [status, setStatus] = useState("idle"); // idle | loading | done | error
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [slow, setSlow] = useState(false);
  const [route, setRoute] = useState(() => parseRoute(window.location.hash));
  const abortRef = useRef(null);
  const headingRef = useRef(null);

  useEffect(() => {
    const onHash = () => setRoute(parseRoute(window.location.hash));
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(form)); } catch { /* ignore */ }
  }, [form]);

  const submit = useCallback(async (e) => {
    e?.preventDefault();
    abortRef.current?.abort();                    // a newer search replaces an older one
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setStatus("loading"); setError(null); setSlow(false);
    if (window.location.hash) window.location.hash = "#/";
    const slowTimer = setTimeout(() => setSlow(true), 4000);
    try {
      const result = await recommend(form, ctrl.signal);
      if (abortRef.current !== ctrl) return;
      setData(result); setStatus("done");
      requestAnimationFrame(() => {
        headingRef.current?.focus({ preventScroll: true });
        if (window.matchMedia("(max-width: 860px)").matches) headingRef.current?.scrollIntoView({ block: "start" });
      });
    } catch (err) {
      if (ctrl.signal.aborted) return;
      setError(describeError(err)); setStatus("error");
    } finally {
      clearTimeout(slowTimer);
      if (abortRef.current === ctrl) setSlow(false);
    }
  }, [form]);

  const loading = status === "loading";
  return (
    <div className="app">
      <aside className="side">
        <header className="brand">
          <h1>Raggy</h1>
          <p>RAG stacks that real projects already built, matched to your constraints.</p>
        </header>
        <RequirementsForm form={form} setForm={setForm} onSubmit={submit} loading={loading} slow={slow}
          fieldErrors={error?.fields} />
      </aside>

      <main className="main">
        {route.name === "precedent" ? (
          <PrecedentPage id={route.id} />
        ) : (
          <>
            {status === "error" && <ErrorBanner error={error} onRetry={submit} />}
            {status === "idle" && <Intro />}
            {data && <div className={loading ? "dim" : undefined}><Results data={data} headingRef={headingRef} /></div>}
            {status === "loading" && !data && <p role="status" className="subtle">Finding stacks…</p>}
          </>
        )}
      </main>
    </div>
  );
}
