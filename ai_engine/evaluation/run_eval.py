"""Run the engine on every labelled case and write a markdown report.

  python -m evaluation.run_eval                 (uses the provider in .env)
  python -m evaluation.run_eval --delay 8       (seconds between API calls; raise it on 429 errors)
  python -m evaluation.run_eval --limit 3       (first 3 cases only)

With LLM_PROVIDER=mock this only tests the script; the numbers are meaningless.
Request text is sent to the provider, so use only invented/non-confidential requests.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.ai_engine import analyze_request_model  # noqa: E402
from backend.config import ConfigError, configure_logging, load_settings  # noqa: E402
from backend.errors import BriefReadyError  # noqa: E402
from backend.llm_client import get_client  # noqa: E402
from evaluation.metrics import CaseMetrics, aggregate, evaluate_case  # noqa: E402


def fmt(x) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def build_report(records, failures, agg, client, settings) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [f"# BriefReady evaluation report", "",
             f"- Run: {now}", f"- Provider / model: {client.provider_name} / {client.model_name or '-'}",
             f"- Cases run: {len(records)} succeeded, {len(failures)} failed", ""]
    if client.is_mock:
        lines += ["> **MOCK PROVIDER: these numbers are meaningless.** The mock returns canned output. "
                  "Re-run with a real provider.", ""]
    lines += [
        "**Read this first.** The gold labels are a small hand-made set (draft labels, to be reviewed by the team). "
        "Matching is lenient and span-based (50% overlap of the shorter evidence span). Precision is pessimistic "
        "when the gold set is incomplete. Question coverage is a proxy for relevance; use the manual review sheet "
        "below for real relevance judgements. With this few cases the numbers are indicative only.", "",
        "## Aggregate metrics (micro-averaged)", "", "| Metric | Value |", "|---|---|"]
    names = {
        "requirement_precision": "Requirement precision", "requirement_recall": "Requirement recall",
        "requirement_f1": "Requirement F1", "classification_accuracy": "Classification accuracy (confirmed vs unclear, on recalled items)",
        "evidence_validity_rate": "Evidence validity rate", "unsupported_requirement_rate": "Unsupported requirement rate",
        "contradiction_precision": "Contradiction precision", "contradiction_recall": "Contradiction recall",
        "contradiction_f1": "Contradiction F1", "missing_info_recall": "Missing-information recall (keyword groups)",
        "question_coverage": "Question coverage of found issues", "avg_questions_per_case": "Average questions per case",
    }
    for key, label in names.items():
        lines.append(f"| {label} | {fmt(agg.get(key))} |")

    lines += ["", "## Per case", "",
              "| Case | Scenario | Req P (matched/pred) | Req R (recalled/gold) | Class. (ok/total) | "
              "Contra (gold/pred/matched) | Missing (recalled/gold) | Questions | Warnings |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in records:
        m: CaseMetrics = r["metrics"]
        lines.append(
            f"| {r['id']} | {r['scenario']} | {m.req_pred_matched}/{m.req_pred} | {m.req_gold_recalled}/{m.req_gold} | "
            f"{m.cls_correct}/{m.cls_total} | {m.contra_gold}/{m.contra_pred}/{m.contra_pred_matched} | "
            f"{m.miss_gold_recalled}/{m.miss_gold} | {m.questions} | {r['warnings']} |")

    if failures:
        lines += ["", "## Failed cases", ""]
        lines += [f"- {cid}: {err}" for cid, err in failures]

    lines += ["", "## Manual review sheet", "",
              "Tick the questions that are relevant and non-redundant. Check unmatched predictions: "
              "they are either engine errors or gaps in the gold labels.", ""]
    for r in records:
        m = r["metrics"]
        lines += [f"### {r['id']} ({r['scenario']})", ""]
        for q in r["questions"]:
            lines.append(f"- [ ] {q}")
        for u in m.unmatched_requirements:
            lines.append(f"- unmatched requirement: {u}")
        for c in m.unmatched_contradictions:
            lines.append(f"- unmatched contradiction: {c}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(ROOT / "examples" / "sample_requests.json"))
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--delay", type=float, default=5.0, help="seconds to wait between API calls")
    parser.add_argument("--out", default=str(ROOT / "evaluation" / "results"))
    args = parser.parse_args()

    try:
        settings = load_settings()
        configure_logging("WARNING")
        client = get_client(settings)
    except ConfigError as exc:
        print(f"CONFIG ERROR: {exc}")
        sys.exit(1)

    cases = json.loads(Path(args.cases).read_text(encoding="utf-8"))
    if args.limit:
        cases = cases[:args.limit]
    if client.is_mock:
        print("WARNING: mock provider; metrics will be meaningless.\n")

    records, failures, raw = [], [], []
    for i, case in enumerate(cases, start=1):
        print(f"[{i}/{len(cases)}] {case['id']} ({case['scenario']}) ...", end=" ", flush=True)
        try:
            result = analyze_request_model(case["request"], client=client, settings=settings)
            metrics = evaluate_case(case, result)
        except (BriefReadyError, ConfigError) as exc:
            print(f"FAILED ({type(exc).__name__})")
            failures.append((case["id"], f"{type(exc).__name__}: {exc}"))
        else:
            print("ok")
            records.append({
                "id": case["id"], "scenario": case["scenario"], "metrics": metrics,
                "warnings": len(result.validation.warnings),
                "questions": [f"{q.id} [{q.priority}] {q.question}" for q in result.clarification_questions],
            })
            raw.append({"id": case["id"], "metrics": asdict(metrics), "result": result.model_dump(mode="json")})
        if i < len(cases) and not client.is_mock:
            time.sleep(args.delay)

    if not records:
        print("No case succeeded; nothing to report.")
        sys.exit(1)

    agg = aggregate([r["metrics"] for r in records])
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9._-]", "_", f"{client.provider_name}_{client.model_name or 'none'}")
    (out_dir / f"results_{tag}.json").write_text(json.dumps(raw, indent=2, ensure_ascii=False), encoding="utf-8")
    report_path = out_dir / f"report_{tag}.md"
    report_path.write_text(build_report(records, failures, agg, client, settings), encoding="utf-8")

    print("\n=== AGGREGATE ===")
    for key, value in agg.items():
        print(f"  {key}: {fmt(value) if isinstance(value, float) or value is None else value}")
    print(f"\nReport: {report_path}")


if __name__ == "__main__":
    main()