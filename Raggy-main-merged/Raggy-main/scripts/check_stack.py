"""Try the rules engine from the command line.

  python -m scripts.check_stack --budget free --hosting local --latency interactive \
      embedder=bge-m3 vector_store=pgvector reranker=bge-reranker-v2-m3
"""
import argparse

from app.services.catalog import load_components, load_rules
from app.services.compatibility import UnknownComponentError, build_stack, evaluate

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", dest="budget_tier", default=None)
    ap.add_argument("--hosting", default=None)
    ap.add_argument("--latency", dest="latency_need", default=None)
    ap.add_argument("components", nargs="+", help="category=name pairs")
    a = ap.parse_args()

    names = dict(kv.split("=", 1) for kv in a.components)
    reqs = {k: v for k, v in vars(a).items() if k in ("budget_tier", "hosting", "latency_need") and v}
    try:
        stack = build_stack(load_components(), names)
    except UnknownComponentError as e:
        raise SystemExit(str(e))
    ev = evaluate(stack, reqs, load_rules())
    print("VALID" if ev.valid else "INVALID")
    for v in ev.violations:
        print(f"  [{v.severity.upper()}] {v.rule_id}: {v.message}")
