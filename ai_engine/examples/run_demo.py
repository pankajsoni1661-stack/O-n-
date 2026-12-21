"""Run the engine on one request.
  python examples/run_demo.py                      (built-in sample request)
  python examples/run_demo.py "your request text"
  python examples/run_demo.py --json "your text"   (print full JSON)
Uses whichever provider is set in .env.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.ai_engine import analyze_request_model  # noqa: E402
from backend.config import ConfigError, configure_logging, load_settings  # noqa: E402
from backend.errors import BriefReadyError  # noqa: E402

DEFAULT = "Build a modern e-commerce website with user login and payment integration. Complete it ASAP."


def show(title: str, lines: list[str]) -> None:
    print(title)
    for line in lines or ["  (none)"]:
        print(line)


def main() -> None:
    args = sys.argv[1:]
    as_json = "--json" in args
    args = [a for a in args if a != "--json"]
    request = args[0] if args else DEFAULT
    try:
        settings = load_settings()
        configure_logging("WARNING")
        result = analyze_request_model(request, settings=settings)
    except (BriefReadyError, ConfigError) as exc:
        print(f"FAILED: {type(exc).__name__}: {exc}")
        sys.exit(1)

    if as_json:
        print(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False))
        return

    m = result.metadata
    print(f"Provider: {m.provider} / {m.model or '-'}  (mock={m.mock})")
    print(f"Overview: {result.project_overview}\n")
    show("CONFIRMED", [f"  {r.id} [{r.category}] {r.description}  <- '{r.evidence}' "
                       f"({r.evidence_match} @ {r.evidence_start}-{r.evidence_end})"
                       for r in result.confirmed_requirements])
    show("UNCLEAR", [f"  {r.id} [{r.category}] {r.description}  <- '{r.evidence}' {r.flags or ''}"
                     for r in result.unclear_requirements])
    show("UNVERIFIED (evidence not found in request)",
         [f"  {r.id} {r.description}  flags={r.flags}" for r in result.unverified_requirements])
    show("MISSING", [f"  {x.id} [{x.priority}] {x.topic}: {x.priority_reason}"
                     for x in result.missing_information])
    show("AMBIGUITIES", [f"  {a.id} '{a.phrase}' valid={a.evidence_valid} {a.flags or ''}: {a.why_ambiguous}"
                         for a in result.ambiguities])
    show("CONTRADICTIONS", [f"  {c.id} ({c.certainty}) {[s.quote for s in c.statements]}: {c.explanation}"
                            for c in result.contradictions])
    show("RISKS", [f"  {k.id} [{k.priority}] {k.description}" for k in result.risks])
    show("QUESTIONS", [f"  {q.id} [{q.priority}] {q.question}  refs={q.related_ids}"
                       for q in result.clarification_questions])
    show("ACCEPTANCE CRITERIA", [f"  {a.id} ({a.approval_status}) {a.text}" for a in result.acceptance_criteria])

    print("\n=== PROJECT BRIEF ===")
    brief = result.project_brief
    print(f"Overview: {brief.overview}")
    for name, items in brief.model_dump().items():
        if name == "overview":
            continue
        show(name.replace("_", " ").upper(), [f"  - {i['text']}  ({i['status']})" for i in items])

    v = result.validation
    print(f"\nEvidence validity rate: {v.evidence_validity_rate}  Unsupported rate: {v.unsupported_requirement_rate}")
    for w in v.warnings:
        print(f"  warning: {w}")


if __name__ == "__main__":
    main()