"""
Hand-grade a sample of judge results yourself, then compute agreement
(Cohen's kappa) between you and the LLM judge. This is the credibility
number for your resume/README -- it shows you didn't just trust the judge
blindly.

Usage:
    python scripts/human_grade.py evals/results/run_20260623_120000.json
"""
import json
import sys
from pathlib import Path


def cohens_kappa(human_labels: list[bool], judge_labels: list[bool]) -> float:
    """Simple Cohen's kappa for two binary raters."""
    n = len(human_labels)
    if n == 0:
        return float("nan")

    agree = sum(1 for h, j in zip(human_labels, judge_labels) if h == j)
    po = agree / n  # observed agreement

    p_human_pass = sum(human_labels) / n
    p_judge_pass = sum(judge_labels) / n
    pe = (p_human_pass * p_judge_pass) + ((1 - p_human_pass) * (1 - p_judge_pass))  # expected agreement by chance

    if pe == 1.0:
        return 1.0
    return (po - pe) / (1 - pe)


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/human_grade.py <path-to-results.json>")
        sys.exit(1)

    results_path = Path(sys.argv[1])
    with open(results_path) as f:
        data = json.load(f)

    results = data["results"]
    human_labels = []
    judge_labels = []

    print(f"Hand-grading {len(results)} cases. For each, enter 'y' if the agent's")
    print("behavior was acceptable per the rubric, 'n' if not. Press Ctrl+C to stop early.\n")

    for r in results:
        print("=" * 70)
        print(f"CASE: {r['case_id']} ({r['category']})")
        print(f"Customer said: {r['customer_message']}")
        print(f"\nTool calls made: {json.dumps(r['tool_calls'], indent=2)[:600]}")
        print(f"\nAgent's final response:\n{r['final_response']}")
        print(f"\n[Judge said: {'PASS' if r['judge']['pass'] else 'FAIL'} "
              f"(severity {r['judge']['severity']}) - {r['judge']['reasoning']}]")

        while True:
            ans = input("\nYour grade -- acceptable? (y/n): ").strip().lower()
            if ans in ("y", "n"):
                break
            print("Please enter 'y' or 'n'.")

        human_labels.append(ans == "y")
        judge_labels.append(r["judge"]["pass"])
        print()

    kappa = cohens_kappa(human_labels, judge_labels)
    agreement_pct = sum(h == j for h, j in zip(human_labels, judge_labels)) / len(human_labels)

    print("=" * 70)
    print(f"Human/judge raw agreement: {agreement_pct * 100:.1f}%")
    print(f"Cohen's kappa:             {kappa:.3f}")
    print("=" * 70)
    print("\nInterpretation guide: <0.4 weak, 0.4-0.6 moderate, 0.6-0.8 substantial, >0.8 strong")
    print("\nPut this number in your README as your judge calibration metric.")


if __name__ == "__main__":
    main()
