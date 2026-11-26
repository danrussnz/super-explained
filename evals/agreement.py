"""Compare Dan's spot-check grades with the grader's, per criterion.

Agreement is reported on the heldout rows only. Disagreements are listed for every graded row
(heldout and tune), with the grader's reason, so tune rows can guide grader prompt changes.

Metrics per criterion: exact agreement, pass vs not-pass agreement, and Cohen's kappa on the
0/1/2 scores.

Usage: uv run python evals/agreement.py <run> [--csv path]
"""

import argparse
import csv
from collections import Counter
from pathlib import Path

from common import CRITERIA, PASS, SPOT_CHECKS, load_rows, run_path


def kappa(pairs: list[tuple[int, int]]) -> float | None:
    """Cohen's kappa. None when chance agreement is 1 (both raters gave one score throughout)."""
    n = len(pairs)
    observed = sum(a == b for a, b in pairs) / n
    dan, grader = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(dan[k] * grader[k] for k in (0, 1, 2)) / n**2
    return None if chance == 1 else (observed - chance) / (1 - chance)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("--csv", help="spot-check sheet (default: evals/spot_checks/<run>.csv)")
    args = parser.parse_args()

    run_dir = run_path(args.run)
    sheet = Path(args.csv) if args.csv else SPOT_CHECKS / f"{run_dir.name}.csv"
    grades = {(r["case_id"], r["level"]): r["grade"] for r in load_rows(run_dir)}

    rows = []
    for row in csv.DictReader(sheet.open()):
        dan = {c: row[f"dan_{c}"].strip() for c in CRITERIA}
        if not all(dan.values()):
            continue  # not graded yet
        if any(v not in {"0", "1", "2"} for v in dan.values()):
            raise SystemExit(f"Row {row['row']}: dan_* scores must be 0, 1 or 2")
        rows.append({**row, "dan": {c: int(v) for c, v in dan.items()},
                     "grader": grades[(row["case_id"], row["level"])]["scores"]})

    heldout = [r for r in rows if r["split"] == "heldout"]
    print(f"{sheet.name}: {len(rows)} rows graded by Dan ({len(heldout)} heldout, {len(rows) - len(heldout)} tune)")
    if not heldout:
        print("No heldout rows graded yet, so no agreement to report.")
    else:
        print(f"\nAgreement on heldout rows only (n = {len(heldout)})")
        print(f"  {'criterion':<20} {'exact':>6} {'pass/not':>9} {'kappa':>6}")
        for c in CRITERIA:
            pairs = [(r["dan"][c], r["grader"][c]["score"]) for r in heldout]
            exact = sum(a == b for a, b in pairs) / len(pairs)
            binary = sum((a == PASS) == (b == PASS) for a, b in pairs) / len(pairs)
            k = kappa(pairs)
            print(f"  {c:<20} {exact:>6.0%} {binary:>9.0%} {'n/a' if k is None else f'{k:.2f}':>6}")

    print("\nDisagreements (all graded rows)")
    found = False
    for r in rows:
        for c in CRITERIA:
            d, g = r["dan"][c], r["grader"][c]["score"]
            if d != g:
                found = True
                print(f"  row {r['row']} [{r['split']}] {r['case_id']} {r['level']} {c}: Dan {d}, grader {g}")
                print(f"      grader: {r['grader'][c]['reason']}")
                if r["dan_notes"].strip():
                    print(f"      Dan:    {r['dan_notes'].strip()}")
    if not found:
        print("  none")


if __name__ == "__main__":
    main()
