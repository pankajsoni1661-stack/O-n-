"""Print the details behind the evaluation numbers, from the latest results file.
  python -m evaluation.inspect_results                 (missing-information topics for every case)
  python -m evaluation.inspect_results case04 case05   (full detail for those cases)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def show(case: dict) -> None:
    r = case["result"]
    print(f"=== {case['id']} ===")
    print("REQUEST:", r["original_request"][:400].replace("\n", " "))
    print("REQUIREMENTS:")
    for x in r["confirmed_requirements"] + r["unclear_requirements"] + r["unverified_requirements"]:
        print(f"  {x['id']} {x['classification']:9} | {x['evidence']}")
    print("MISSING:")
    for m in r["missing_information"]:
        print(f"  {m['id']} [{m['priority']}] {m['topic']}")
    print("CONTRADICTIONS:")
    for c in r["contradictions"]:
        print(f"  {c['id']} ({c['certainty']}) " + " | ".join(s["quote"] for s in c["statements"]))
    print("QUESTIONS:")
    for q in r["clarification_questions"]:
        print(f"  {q['id']} [{q['priority']}] {q['question']}")
    print("WARNINGS:")
    for w in r["validation"]["warnings"]:
        print("  " + w)
    print()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    files = list((ROOT / "evaluation" / "results").glob("results_*.json"))
    if not files:
        print("No results file found. Run: python -m evaluation.run_eval")
        sys.exit(1)
    path = max(files, key=lambda p: p.stat().st_mtime)
    data = json.loads(path.read_text(encoding="utf-8"))
    wanted = set(sys.argv[1:])
    print(f"File: {path.name}\n")
    for case in data:
        if not wanted:
            topics = [f"[{m['priority']}] {m['topic']}" for m in case["result"]["missing_information"]]
            print(f"{case['id']} MISSING: {topics}")
        elif case["id"] in wanted:
            show(case)


if __name__ == "__main__":
    main()