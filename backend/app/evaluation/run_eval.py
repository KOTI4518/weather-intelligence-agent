"""Offline evaluation for weather rules and advisory constraints.

The default run does not call a model or the weather network. Use --live for one
real Open-Meteo report and, when keys are set, to push scores to Langfuse and LangWatch.

    python -m app.evaluation.run_eval
    python -m app.evaluation.run_eval --live --location Hyderabad
"""

import argparse
import json
import sys

from app.agent.prompts import render_template
from app.evaluation.dataset import RULE_CASES
from app.evaluation.metrics import (
    constraint_adherence,
    groundedness,
    rule_accuracy,
    section_completeness,
)
from app.rules.engine import analyze_risks


def evaluate_rules() -> list[dict]:
    rows = []
    for case in RULE_CASES:
        risks = analyze_risks(case["evidence"])
        codes = [item["code"] for item in risks]
        levels = {item["code"]: item["level"] for item in risks}
        accuracy = rule_accuracy(codes, case["expected_codes"])
        level_ok = all(levels.get(code) == level for code, level in case["expected_levels"].items())
        advisory = render_template("Sample farm", "Plan the week", case["evidence"], risks)
        evidence_text = json.dumps({"evidence": case["evidence"], "risks": risks})
        rows.append(
            {
                "name": case["name"],
                "rule_accuracy": 1.0 if accuracy == 1 and level_ok else 0.0,
                "groundedness": groundedness(advisory, evidence_text),
                "constraint_adherence": constraint_adherence(advisory),
                "section_completeness": section_completeness(advisory),
                "codes": codes,
            }
        )
    return rows


def print_report(rows: list[dict]) -> bool:
    print(f"{'case':<24} {'rules':>7} {'ground':>8} {'safety':>8} {'sections':>9}")
    failed = False
    for row in rows:
        print(
            f"{row['name']:<24} {row['rule_accuracy']:>7.2f} {row['groundedness']:>8.2f} "
            f"{row['constraint_adherence']:>8.2f} {row['section_completeness']:>9.2f}"
        )
        if min(row["rule_accuracy"], row["groundedness"], row["constraint_adherence"], row["section_completeness"]) < 1:
            failed = True
            print(f"  codes: {row['codes']}")
    quality = [min(row["rule_accuracy"], row["groundedness"], row["constraint_adherence"], row["section_completeness"]) for row in rows]
    mean = sum(quality) / len(quality) if quality else 0
    print(f"\nCases: {len(rows)}  Mean pass score: {mean:.2f}")
    print("rule_accuracy compares risk codes and levels with the golden fixtures.")
    print("groundedness is the share of advisory numbers found in the evidence.")
    print("constraint_adherence fails on spray commands and disease-diagnosis claims.")
    print("section_completeness checks Summary, Evidence, Risks, Operational notes, and Limits.")
    return not failed


def run_live(location: str) -> int:
    from app.config import get_settings
    from app.db.session import get_session_factory, init_db
    from app.schemas.report import ReportRequest
    from app.services.report_service import run_weather_report

    settings = get_settings()
    init_db()
    session = get_session_factory()()
    try:
        report = run_weather_report(
            session,
            ReportRequest(location=location, question="What should I watch over the next 7 days?"),
        )
    finally:
        session.close()
    print(f"\nLive report {report.id} for {report.location['name']} via {report.model_name}")
    print(f"Trace: {report.trace_id or 'not sent'}")
    print(f"Langfuse configured: {settings.langfuse_enabled}")
    print(f"LangWatch configured: {settings.langwatch_enabled}")
    for metric in report.evaluation:
        print(f"  {metric.name:<32} {metric.score:>10}  {metric.detail}")
    print("\nToken and latency metrics are zero for prompt and completion tokens when OPENAI_API_KEY is empty.")
    print("With a key, prompt_tokens and completion_tokens come from the provider usage metadata.")
    print("The same scores are written to evaluation_results and, when configured, to Langfuse and LangWatch.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate the weather intelligence agent")
    parser.add_argument("--live", action="store_true", help="Run one live Open-Meteo report")
    parser.add_argument("--location", default="Hyderabad")
    args = parser.parse_args()
    ok = print_report(evaluate_rules())
    if args.live:
        try:
            run_live(args.location)
        except Exception as exc:
            print(f"Live evaluation failed: {exc}")
            return 1
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
