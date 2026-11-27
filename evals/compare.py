"""Compare two runs: pass rate per criterion, and the answers that flipped between pass and fail.

Only answers present in both runs are compared, so a run over a subset of cases can be compared
with a full run. Warns if both the assistant and the grader changed between the runs.

Usage: uv run python evals/compare.py <runA> <runB>
"""

import json
import sys

from common import CRITERIA, PASS, load_cases, load_rows, run_path


def scored(run_dir) -> dict:
    return {(r["case_id"], r["level"]): r for r in load_rows(run_dir) if "scores" in r["grade"]}


def pass_rate(rows: list[dict], criterion: str | None) -> str:
    if not rows:
        return "  n/a"
    if criterion:
        n = sum(r["grade"]["scores"][criterion]["score"] == PASS for r in rows)
    else:
        n = sum(all(r["grade"]["scores"][c]["score"] == PASS for c in CRITERIA) for r in rows)
    return f"{100 * n / len(rows):3.0f}%"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("Usage: uv run python evals/compare.py <runA> <runB>")
    dir_a, dir_b = run_path(sys.argv[1]), run_path(sys.argv[2])
    cfg_a = json.loads((dir_a / "config.json").read_text())
    cfg_b = json.loads((dir_b / "config.json").read_text())
    a, b = scored(dir_a), scored(dir_b)
    cases = load_cases()
    shared = sorted(set(a) & set(b))

    print(f"A: {dir_a.name}\nB: {dir_b.name}")
    changed = [part for part, key in (("assistant", "assistant_prompt_version"), ("grader", "grader_prompt_version"))
               if cfg_a[key] != cfg_b[key]]
    print(f"Changed: {', '.join(changed) or 'nothing'}")
    if len(changed) == 2:
        print("WARNING: both the assistant and the grader changed, so score changes can't be traced to one.")
    print(f"{len(shared)} answers in both runs\n")

    for title, keys in (("Verified cases only (reportable)", [k for k in shared if cases[k[0]]["verified"]]),
                        ("All cases (indicative)", shared)):
        print(f"{title}, n = {len(keys)}")
        print(f"  {'criterion':<20} {'A':>5} {'B':>5}")
        for c in (*CRITERIA, None):
            print(f"  {c or 'all 5':<20} {pass_rate([a[k] for k in keys], c):>5} {pass_rate([b[k] for k in keys], c):>5}")
        print()

    print("Flips between pass and not-pass ([V] = verified)")
    flips = 0
    for k in shared:
        for c in CRITERIA:
            sa, sb = a[k]["grade"]["scores"][c]["score"], b[k]["grade"]["scores"][c]["score"]
            if (sa == PASS) != (sb == PASS):
                flips += 1
                mark = "[V]" if cases[k[0]]["verified"] else "   "
                way = "fixed " if sb == PASS else "BROKE "
                print(f"  {mark} {way} {k[0]} {k[1]:<8} {c}: {sa} -> {sb}")
                if sb != PASS:
                    print(f"         {b[k]['grade']['scores'][c]['reason']}")
    print(f"  {flips} flips" if flips else "  none")


if __name__ == "__main__":
    main()
