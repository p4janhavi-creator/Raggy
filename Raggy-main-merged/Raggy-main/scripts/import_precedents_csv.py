"""Import checked precedent rows from CSV into the production seed file.

Run from the repository root:
    python -m scripts.import_precedents_csv --write

Only rows with checked=yes are considered. Existing titles and source URLs are skipped.
"""
import argparse
import csv
import json
from pathlib import Path

from app.schemas.catalog import CATEGORIES
from app.schemas.precedent import PrecedentSeed
from app.services.catalog import DATA_DIR, load_components

COMPONENT_CATEGORIES = CATEGORIES


def import_rows(csv_path: Path, seed_path: Path, write: bool = False) -> tuple[int, int]:
    seed = json.loads(seed_path.read_text(encoding="utf-8"))
    existing = seed["precedents"]
    titles = {p["title"].strip().casefold() for p in existing}
    urls = {p["source_url"].strip().rstrip("/") for p in existing}
    catalog = load_components()
    known = {cat: {item.name for item in items} for cat, items in catalog.items()}
    additions = []
    skipped = 0
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row.get("checked", "").strip().lower() != "yes":
                skipped += 1
                continue
            title, url = row["title"].strip(), row["source_url"].strip()
            if title.casefold() in titles or url.rstrip("/") in urls:
                skipped += 1
                continue
            components = {cat: row[cat].strip() for cat in COMPONENT_CATEGORIES if row.get(cat, "").strip()}
            for cat, name in components.items():
                if name not in known[cat]:
                    raise ValueError(f"Unknown component in {title}: {cat}={name}")
            results = {
                "evidence_level": row["evidence_level"].strip(),
                "source_check_status": "checked_yes_in_supplied_csv",
            }
            if row.get("reported_results", "").strip():
                results["reported_results"] = row["reported_results"].strip()
            entry = {
                "title": title, "use_case": row["use_case"].strip(),
                "data_type": row["data_type"].strip(), "scale": row["scale"].strip(),
                "latency_need": row["latency_need"].strip(), "budget_tier": row["budget_tier"].strip(),
                "hosting": row["hosting"].strip(), "components": components,
                "results": results, "source_url": url, "source_type": row["source_type"].strip(),
            }
            validated = PrecedentSeed(**entry)
            additions.append(validated.model_dump())
            titles.add(title.casefold())
            urls.add(url.rstrip("/"))
    if write and additions:
        seed["precedents"].extend(additions)
        seed_path.write_text(json.dumps(seed, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return len(additions), skipped


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DATA_DIR / "precedents_to_verify.csv")
    parser.add_argument("--seed", type=Path, default=DATA_DIR / "precedents.seed.json")
    parser.add_argument("--write", action="store_true", help="write additions to the seed file")
    args = parser.parse_args()
    added, skipped = import_rows(args.input, args.seed, args.write)
    print(f"New valid records: {added}; skipped/unselected: {skipped}; written: {args.write}")


if __name__ == "__main__":
    main()
