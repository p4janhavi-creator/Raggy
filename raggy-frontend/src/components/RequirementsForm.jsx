import { FIELDS, USE_CASE_MAX } from "../lib.js";

export default function RequirementsForm({ form, setForm, onSubmit, loading, slow, fieldErrors = {} }) {
  const set = (name, value) => setForm((f) => ({ ...f, [name]: value }));
  return (
    <form className="panel" onSubmit={onSubmit} aria-busy={loading}>
      {FIELDS.map((f) => (
        <fieldset key={f.name} className="field">
          <legend>{f.legend}</legend>
          <div className={`choices choices-${f.options.length}`}>
            {f.options.map(([value, label]) => (
              <label key={value} className="choice">
                <input type="radio" name={f.name} value={value}
                  checked={form[f.name] === value} onChange={() => set(f.name, value)} />
                <span>{label}</span>
              </label>
            ))}
          </div>
          {fieldErrors[f.name] && <p className="field-error">{fieldErrors[f.name]}</p>}
        </fieldset>
      ))}

      <div className="field">
        <label htmlFor="use_case" className="legend">Describe your project <span className="optional">(optional)</span></label>
        <textarea id="use_case" rows={4} maxLength={USE_CASE_MAX} value={form.use_case}
          placeholder="e.g. Search my own markdown notes, fully offline"
          onChange={(e) => set("use_case", e.target.value)} aria-describedby="use_case_help" />
        <p id="use_case_help" className="help">
          Used to rank stacks from similar projects higher. It never overrides your budget or hosting limits.
          <span className="count">{form.use_case.length}/{USE_CASE_MAX}</span>
        </p>
        {fieldErrors.use_case && <p className="field-error">{fieldErrors.use_case}</p>}
      </div>

      <label className="check">
        <input type="checkbox" checked={form.explain} onChange={(e) => set("explain", e.target.checked)} />
        <span>Explain the results with AI</span>
      </label>

      <button type="submit" className="btn btn-primary" disabled={loading}>
        {loading ? "Finding stacks…" : "Find stacks"}
      </button>
      {slow && (
        <p className="help" role="status">
          Still working. A free server can take up to a minute to wake up.
        </p>
      )}
    </form>
  );
}
