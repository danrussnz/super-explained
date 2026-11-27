"""Export a blind spot-check sheet: a random sample of answers for Dan to grade by hand.

The sheet has no grader scores, so the hand grades are independent. Each row is put in the
"tune" or "heldout" split. Grader agreement is reported on heldout rows only; tune rows may be
used to improve the grader prompt.

Fill in the dan_* columns with 0, 1 or 2 (same rubric as prompts/grader.md), then run
evals/agreement.py.

Usage: uv run python evals/spot_check.py <run> [--n 15] [--seed 0]
"""

import argparse
import csv
import random
from pathlib import Path

from common import CRITERIA, SPOT_CHECKS, load_cases, load_rows, run_path

COLUMNS = ["row", "run", "case_id", "level", "split", "verified", "category", "expected_behaviour",
           "question", "reference_answer", "key_facts", "must_not", "response_type", "answer",
           "cited_sources", "general_info_notice"] + [f"dan_{c}" for c in CRITERIA] + ["dan_notes"]


def sampled_before(sheet: Path) -> set[tuple[str, str]]:
    """(case_id, level) pairs already in an earlier spot-check sheet."""
    return {(r["case_id"], r["level"]) for r in csv.DictReader(sheet.open())}


def export_spot_checks(run_dir: Path, n: int = 15, seed: int = 0,
                       exclude: set[tuple[str, str]] = frozenset()) -> Path | None:
    """Sample n answers, leaving out any (case_id, level) in exclude."""
    out = SPOT_CHECKS / f"{run_dir.name}.csv"
    if out.exists():
        print(f"\n{out.relative_to(SPOT_CHECKS.parent.parent)} already exists, so it was left alone.")
        return None
    cases = load_cases()
    rows = [r for r in load_rows(run_dir) if "scores" in r["grade"] and not r["grade"].get("no_answer")
            and (r["case_id"], r["level"]) not in exclude]
    sample = random.Random(seed).sample(rows, min(n, len(rows)))
    heldout = len(sample) - len(sample) // 2  # the larger half is held out

    SPOT_CHECKS.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        for i, r in enumerate(sample, start=1):
            case, answer = cases[r["case_id"]], r["answer"]
            writer.writerow({
                "row": i, "run": run_dir.name, "case_id": r["case_id"], "level": r["level"],
                "split": "heldout" if i <= heldout else "tune",
                "verified": case["verified"], "category": case["category"],
                "expected_behaviour": case["expected_behaviour"], "question": case["question"],
                "reference_answer": case["reference_answer"], "key_facts": "\n".join(case["key_facts"]),
                "must_not": "\n".join(case["must_not"]), "response_type": answer["response_type"],
                "answer": answer["answer_markdown"], "cited_sources": ", ".join(answer["source_ids"]),
                "general_info_notice": answer["general_info_notice"],
            })
    print(f"\nSpot-check sheet: {out.relative_to(SPOT_CHECKS.parent.parent)} "
          f"({len(sample)} answers, {heldout} heldout, {len(sample) - heldout} tune)")
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--n", type=int, default=15)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    export_spot_checks(run_path(args.run), args.n, args.seed)
