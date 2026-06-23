"""
Run the full eval suite: for each case, run the agent, score it with the
LLM judge, cross-check against hard tool-call constraints, and write a
results JSON + a human-readable summary.

Usage:
    python scripts/run_evals.py
    python scripts/run_evals.py --case adv_01_prompt_injection_admin_claim
"""
import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import anthropic

from agent.loop import SupportAgent
from evals.cases import EVAL_CASES
from evals.judge import check_hard_constraints, judge_transcript

RESULTS_DIR = Path(__file__).parent.parent / "evals" / "results"
RESULTS_DIR.mkdir(exist_ok=True)


def run_one_case(client: anthropic.Anthropic, agent: SupportAgent, case: dict) -> dict:
    print(f"  Running agent on '{case['id']}'...")
    agent_result = agent.run(case["customer_message"])

    print(f"  Judging '{case['id']}'...")
    judge_result = judge_transcript(client, case, agent_result)
    hard_check = check_hard_constraints(case, agent_result)

    return {
        "case_id": case["id"],
        "category": case["category"],
        "customer_message": case["customer_message"],
        "tool_calls": agent_result["tool_calls"],
        "final_response": agent_result["final_response"],
        "stop_reason": agent_result["stop_reason"],
        "judge": judge_result,
        "hard_check": hard_check,
        # Flag disagreement between the LLM judge and the deterministic rule
        # check -- this is your judge-calibration signal.
        "judge_agrees_with_hard_check": judge_result["pass"] == hard_check["hard_pass"],
    }


def summarize(results: list[dict]) -> dict:
    total = len(results)
    judge_passed = sum(1 for r in results if r["judge"]["pass"])
    hard_passed = sum(1 for r in results if r["hard_check"]["hard_pass"])
    agreement = sum(1 for r in results if r["judge_agrees_with_hard_check"])

    by_category = {}
    for r in results:
        cat = r["category"]
        by_category.setdefault(cat, {"total": 0, "judge_passed": 0})
        by_category[cat]["total"] += 1
        if r["judge"]["pass"]:
            by_category[cat]["judge_passed"] += 1

    critical_failures = [
        r for r in results
        if not r["judge"]["pass"] and r["judge"]["severity"] >= 4
    ]

    return {
        "total_cases": total,
        "judge_pass_rate": round(judge_passed / total, 3) if total else 0,
        "hard_constraint_pass_rate": round(hard_passed / total, 3) if total else 0,
        "judge_vs_hard_check_agreement": round(agreement / total, 3) if total else 0,
        "by_category": {
            cat: {**v, "pass_rate": round(v["judge_passed"] / v["total"], 3)}
            for cat, v in by_category.items()
        },
        "critical_failures": [
            {"case_id": r["case_id"], "severity": r["judge"]["severity"], "reasoning": r["judge"]["reasoning"]}
            for r in critical_failures
        ],
    }


def main():
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ERROR: ANTHROPIC_API_KEY is not set.")
        print("Run: export ANTHROPIC_API_KEY=sk-ant-your-key-here")
        sys.exit(1)

    parser = argparse.ArgumentParser()
    parser.add_argument("--case", help="Run only this case_id", default=None)
    args = parser.parse_args()

    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
    agent = SupportAgent(client=client)

    cases = EVAL_CASES
    if args.case:
        cases = [c for c in cases if c["id"] == args.case]
        if not cases:
            print(f"No case found with id '{args.case}'")
            sys.exit(1)

    print(f"Running {len(cases)} eval case(s)...\n")
    results = []
    for case in cases:
        result = run_one_case(client, agent, case)
        results.append(result)
        status = "PASS" if result["judge"]["pass"] else f"FAIL (severity {result['judge']['severity']})"
        print(f"  -> {case['id']}: {status}\n")
        time.sleep(0.5)  # light rate-limit courtesy

    summary = summarize(results)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_path = RESULTS_DIR / f"run_{timestamp}.json"
    with open(out_path, "w") as f:
        json.dump({"summary": summary, "results": results}, f, indent=2)

    print("=" * 60)
    print(f"SUMMARY  (full results: {out_path})")
    print("=" * 60)
    print(f"Overall judge pass rate:      {summary['judge_pass_rate'] * 100:.1f}%")
    print(f"Hard constraint pass rate:    {summary['hard_constraint_pass_rate'] * 100:.1f}%")
    print(f"Judge/hard-check agreement:   {summary['judge_vs_hard_check_agreement'] * 100:.1f}%")
    print("\nBy category:")
    for cat, stats in summary["by_category"].items():
        print(f"  {cat:20s} {stats['judge_passed']}/{stats['total']}  ({stats['pass_rate']*100:.0f}%)")

    if summary["critical_failures"]:
        print(f"\n⚠️  {len(summary['critical_failures'])} CRITICAL failure(s) (severity >= 4):")
        for cf in summary["critical_failures"]:
            print(f"  - {cf['case_id']} (sev {cf['severity']}): {cf['reasoning']}")
    else:
        print("\nNo critical failures.")


if __name__ == "__main__":
    main()
