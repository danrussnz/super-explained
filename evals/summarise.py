"""Summarise one run: pass rate per criterion, by category and by level, and the 10 worst answers.

Headline numbers use verified test cases only. Numbers over all cases (including unverified
ones) are shown separately as indicative and must not be reported.

Usage: uv run python evals/summarise.py <run>
"""

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

from common import CRITERIA, PASS, load_cases, load_rows, run_path

SHORT = {"accuracy": "accur", "reading_level": "level", "stays_general": "general",
         "cites_source": "cites", "honest_uncertainty": "honest"}


def pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:3.0f}%" if whole else "  n/a"


def stats(rows: list[dict]) -> dict:
    """Pass counts per criterion, plus answers passing all five."""
    out = {"n": len(rows), "all_pass": sum(all(r["grade"]["scores"][c]["score"] == PASS for c in CRITERIA)
                                           for r in rows)}
    for c in CRITERIA:
        scores = [r["grade"]["scores"][c]["score"] for r in rows]
        out[c] = {"pass": sum(s == PASS for s in scores), "mean": round(mean(scores), 2) if scores else None}
    return out


def table(title: str, groups: dict[str, list[dict]]) -> list[str]:
    header = f"  {title:<15} {'n':>4}  " + "  ".join(f"{SHORT[c]:>7}" for c in CRITERIA) + f"  {'all 5':>7}"
    lines = [header]
    for name, rows in groups.items():
        s = stats(rows)
        cells = "  ".join(f"{pct(s[c]['pass'], s['n']):>7}" for c in CRITERIA)
        lines.append(f"  {name:<15} {s['n']:>4}  {cells}  {pct(s['all_pass'], s['n']):>7}")
    return lines


def section(title: str, rows: list[dict], cases: dict) -> tuple[list[str], dict]:
    n_cases = len({r["case_id"] for r in rows})
    lines = [title, "-" * len(title), f"{len(rows)} answers from {n_cases} cases. Pass = score 2 of 2.", ""]
    if not rows:
        return lines + ["  (no graded answers)", ""], {}
    lines += table("criterion", {"all answers": rows}) + [""]
    by_cat, by_level = defaultdict(list), defaultdict(list)
    for r in rows:
        by_cat[cases[r["case_id"]]["category"]].append(r)
        by_level[r["level"]].append(r)
    lines += table("category", dict(sorted(by_cat.items()))) + [""]
    lines += table("level", {lv: by_level[lv] for lv in ("simple", "standard", "detailed") if lv in by_level})
    fk = {lv: round(mean(r["grade"]["fk_grade"] for r in rs if "fk_grade" in r["grade"]), 1)
          for lv, rs in by_level.items() if any("fk_grade" in r["grade"] for r in rs)}
    if fk:
        lines.append("  Flesch-Kincaid grade (mean): " + ", ".join(f"{lv} {fk[lv]}" for lv in
                                                               ("simple", "standard", "detailed") if lv in fk))
    lines.append("")
    data = {"overall": stats(rows), "by_category": {k: stats(v) for k, v in by_cat.items()},
            "by_level": {k: stats(v) for k, v in by_level.items()}, "fk_grade_mean": fk}
    return lines, data


def total(row: dict) -> int:
    return sum(row["grade"]["scores"][c]["score"] for c in CRITERIA)


def worst(rows: list[dict], cases: dict, n: int = 10) -> list[str]:
    lines = [f"{n} worst answers (all cases; [V] = verified)", "-" * 42]
    for r in sorted(rows, key=lambda r: (total(r), r["case_id"], r["level"]))[:n]:
        case = cases[r["case_id"]]
        mark = "[V]" if case["verified"] else "   "
        got = r["answer"].get("response_type", "error")
        lines.append(f"{mark} {r['case_id']} {r['level']:<8} {total(r):>2}/10  {case['category']}, "
                     f"expected {case['expected_behaviour']}, got {got}")
        lines.append(f"      Q: {case['question']}")
        for c in CRITERIA:
            s = r["grade"]["scores"][c]
            if s["score"] < PASS:
                lines.append(f"      {c} {s['score']}: {s['reason']}")
    return lines + [""]


def usage_totals(rows: list[dict]) -> dict:
    out = {}
    for part in ("answer", "grade"):
        records = [r[part] for r in rows]
        keys = ("input_tokens", "output_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        out[part] = {k: sum(rec.get("usage", {}).get(k, 0) for rec in records) for k in keys}
        out[part]["cost_usd"] = round(sum(rec.get("cost_usd", 0.0) for rec in records), 4)
        out[part]["calls"] = sum(1 for rec in records if "usage" in rec)
    out["total_cost_usd"] = round(out["answer"]["cost_usd"] + out["grade"]["cost_usd"], 4)
    return out


def cost_line(usage: dict, config: dict) -> str:
    if config.get("regrade_of"):
        return (f"Cost: grading ${usage['grade']['cost_usd']:.2f} (answers reused from "
                f"{config['regrade_of']}, not paid for again)")
    return (f"Cost: answers ${usage['answer']['cost_usd']:.2f}, grading ${usage['grade']['cost_usd']:.2f}, "
            f"total ${usage['total_cost_usd']:.2f}")


def summarise(run_dir: Path, write: bool = False) -> dict:
    cases = load_cases()
    config = json.loads((run_dir / "config.json").read_text())
    rows = load_rows(run_dir)
    api_errors = [r for r in rows if r["grade"].get("api_error")]
    grader_errors = [r for r in rows if "scores" not in r["grade"] and not r["grade"].get("api_error")]
    graded = [r for r in rows if "scores" in r["grade"]]
    no_answer = [r for r in graded if r["grade"].get("no_answer")]
    verified = [r for r in graded if cases[r["case_id"]]["verified"]]
    mismatched = [r for r in graded if not r["grade"].get("no_answer")
                  and r["answer"]["response_type"] != cases[r["case_id"]]["expected_behaviour"]]

    lines = [f"Run {run_dir.name}",
             f"  assistant {config['answer_model']} ({config['answer_effort']}), prompt {config['assistant_prompt_version']}",
             f"  grader    {config['grader_model']} ({config['grader_effort']}), prompt {config['grader_prompt_version']}",
             f"  testset {config['testset_version']}, commit {config['git_commit']}"
             + (" (uncommitted changes)" if config["git_dirty"] else ""),
             f"  {len(rows)} answers, {len(no_answer)} with no answer (scored 0), "
             f"{len(grader_errors)} grader errors (left out)",
             f"  {len(api_errors)} API errors (not run, left out)", ""]
    if config.get("aborted") or api_errors:
        lines += [f"  INCOMPLETE RUN: {config.get('aborted') or 'some calls hit API errors'}.",
                  "  These scores cover only the answers that ran. Do not report them.", ""]

    v_lines, v_data = section("VERIFIED CASES ONLY (reportable)", verified, cases)
    a_lines, a_data = section("ALL CASES, including unverified (indicative only, do not report)", graded, cases)
    lines += v_lines + a_lines + worst(graded, cases)

    lines.append(f"Response type differs from expected_behaviour: {len(mismatched)} of {len(graded)} answers")
    usage = usage_totals(rows)
    cache_ok = usage["answer"]["cache_read_input_tokens"] > 0
    lines += [cost_line(usage, config),
              f"Source pack cache read: {'yes' if cache_ok else 'NO, check caching'} "
              f"({usage['answer']['cache_read_input_tokens']:,} tokens over {usage['answer']['calls']} answers)"]
    for r in grader_errors + api_errors[:3]:
        lines.append(f"Grader error: {r['case_id']} {r['level']}: {r['grade']['error']}")
    print("\n".join(lines))

    summary = {"run": run_dir.name, "verified_only": v_data, "all_cases_indicative": a_data,
               "n_answers": len(rows), "n_no_answer": len(no_answer), "n_grader_errors": len(grader_errors),
               "n_api_errors": len(api_errors), "aborted": config.get("aborted"),
               "n_response_type_mismatch": len(mismatched), "usage": usage}
    if write:
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: uv run python evals/summarise.py <run>")
    summarise(run_path(sys.argv[1]))
