import { describe, expect, it } from "vitest";
import {
  describeError, evidenceInfo, formatValue, hostname, isHttpUrl, parseRoute,
  retryAfterSeconds, scorePercent, splitCitations,
} from "./lib.js";

describe("splitCitations", () => {
  it("separates text and [n] markers in order", () => {
    expect(splitCitations("A [1] fits, [2]. Done")).toEqual([
      { type: "text", value: "A " }, { type: "cite", n: 1 },
      { type: "text", value: " fits, " }, { type: "cite", n: 2 },
      { type: "text", value: ". Done" },
    ]);
  });
  it("handles no citations, adjacent citations and a leading one", () => {
    expect(splitCitations("plain")).toEqual([{ type: "text", value: "plain" }]);
    expect(splitCitations("[1][2]")).toEqual([{ type: "cite", n: 1 }, { type: "cite", n: 2 }]);
    expect(splitCitations("")).toEqual([]);
  });
  it("ignores brackets that are not numbers", () => {
    expect(splitCitations("see [a] and [1x]")).toEqual([{ type: "text", value: "see [a] and [1x]" }]);
  });
});

describe("scorePercent", () => {
  it("rounds and clamps", () => {
    expect(scorePercent(0.876)).toBe(88);
    expect(scorePercent(-1)).toBe(0);
    expect(scorePercent(3)).toBe(100);
  });
});

describe("urls", () => {
  it("shows the host without www", () => expect(hostname("https://www.arxiv.org/abs/1")).toBe("arxiv.org"));
  it("falls back to the raw text", () => expect(hostname("not a url")).toBe("not a url"));
  it("only treats http(s) as safe links", () => {
    expect(isHttpUrl("https://x.dev")).toBe(true);
    expect(isHttpUrl("javascript:alert(1)")).toBe(false);
    expect(isHttpUrl("nope")).toBe(false);
  });
});

describe("retryAfterSeconds", () => {
  it("prefers the header", () => expect(retryAfterSeconds("42", "Try again in 5s.")).toBe(42));
  it("falls back to the message", () => expect(retryAfterSeconds(null, "Too many requests. Try again in 17s.")).toBe(17));
  it("returns null when unknown", () => expect(retryAfterSeconds(null, "slow down")).toBeNull());
});

describe("describeError", () => {
  it("rate limit uses the wait time", () => {
    expect(describeError({ code: "rate_limited", retryAfter: 1 }).body).toBe("Wait 1 second and try again.");
    expect(describeError({ code: "rate_limited", retryAfter: 30 }).body).toBe("Wait 30 seconds and try again.");
    expect(describeError({ code: "rate_limited" }).body).toContain("minute");
  });
  it("validation errors map fields", () => {
    const d = describeError({ code: "validation_error", details: [{ field: "use_case", message: "too long" }] });
    expect(d.fields).toEqual({ use_case: "too long" });
  });
  it("network and unknown errors are readable", () => {
    expect(describeError({ code: "network" }).title).toBe("Can't reach the API");
    expect(describeError(new Error("boom")).body).toBe("boom");
    expect(describeError(undefined).title).toBe("Something went wrong");
  });
});

describe("parseRoute", () => {
  it("reads precedent ids", () => expect(parseRoute("#/precedent/12")).toEqual({ name: "precedent", id: 12 }));
  it("defaults to home", () => {
    expect(parseRoute("")).toEqual({ name: "home" });
    expect(parseRoute("#/precedent/abc")).toEqual({ name: "home" });
    expect(parseRoute("#/other")).toEqual({ name: "home" });
  });
});

describe("misc", () => {
  it("evidenceInfo falls back for unknown levels", () => expect(evidenceInfo("???").label).toBe("Self-described"));
  it("formatValue", () => {
    expect(formatValue({ a: 1 })).toBe('{\n  "a": 1\n}');
    expect(formatValue(null)).toBe("");
    expect(formatValue(0.5)).toBe("0.5");
  });
});
