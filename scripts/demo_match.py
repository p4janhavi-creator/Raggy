"""Try the matcher without a database.
  python -m scripts.demo_match --budget free --hosting local --data-type mixed --scale small --latency interactive
Uses data/precedents.seed.json, or the unverified candidates with --candidates."""
import argparse

from app.services.catalog import DATA_DIR, load_components, load_precedent_seed, load_rules
from app.services.matcher import PrecedentView, Requirements, match

CHOICES = {
    "data-type": ["pdf_docs", "web_pages", "code", "tabular", "chat_logs", "mixed"],
    "scale": ["small", "medium", "large"],
    "latency": ["realtime", "interactive", "batch"],
    "budget": ["free", "low", "enterprise"],
    "hosting": ["local", "cloud", "hybrid"],
}


def main() -> None:
    ap = argparse.ArgumentParser()
    for k, v in CHOICES.items():
        ap.add_argument(f"--{k}", choices=v, required=True)
    ap.add_argument("--candidates", action="store_true", help="use precedents.candidates.json")
    ap.add_argument("--limit", type=int, default=5)
    a = ap.parse_args()

    path = DATA_DIR / ("precedents.candidates.json" if a.candidates else "precedents.seed.json")
    views = [PrecedentView.from_seed(p) for p in load_precedent_seed(path)]
    if not views:
        raise SystemExit(f"No precedents in {path.name}. Add verified entries, or use --candidates.")
    req = Requirements(a.data_type, a.scale, a.latency, a.budget, a.hosting)
    res = match(views, req, load_components(), load_rules(), limit=a.limit)

    print(f"\nRequirements: {req.as_dict()}\n")
    for i, m in enumerate(res.matches, 1):
        p = m.precedent
        print(f"{i}. {p.title}  score={m.score}  [{p.evidence_level}]")
        print("   stack:", ", ".join(f"{c}={n}" for c, n in p.components.items()))
        for w in m.warnings:
            print("   warn:", w.message)
        print("   source:", p.source_url)
    if not res.matches:
        print("No matching precedents.")
    for e in res.excluded:
        print(f"excluded: {e.precedent.title} ({e.reason})")


if __name__ == "__main__":
    main()
