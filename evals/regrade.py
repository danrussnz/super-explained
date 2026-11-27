"""Grade the saved answers of an earlier run again, with the current grader prompt.

Use this when only the grader changed: the answers are copied unchanged, so any change in
scores comes from the grader. Writes a new run folder (the source run is never touched),
prints the summary, and exports a fresh spot-check sheet that leaves out every answer already
in the source run's sheet, so it can be graded as a clean held-out check.

Usage:
  uv run python evals/regrade.py <source run> --label <name> [--limit N] [--batch] [--yes]

--batch grades through the Message Batches API at half price (usually under an hour).
"""

import argparse
import json
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

from batch_grade import grade_in_batch
from common import RUNS, SPOT_CHECKS, load_cases, load_rows, read_jsonl, run_path
from grade import GRADER_PROMPT_PATH, grade
from run_eval import API_ERRORS, MAX_API_ERRORS_IN_A_ROW, git, sha
from spot_check import export_spot_checks, sampled_before
from summarise import summarise
from superx import config


def grade_one(case: dict, answer: dict) -> dict:
    key = {"case_id": answer["case_id"], "level": answer["level"]}
    try:
        return {**key, **grade(case, answer)}
    except API_ERRORS as e:
        return {**key, "error": f"{type(e).__name__}: {e}", "api_error": True, "cost_usd": 0.0}
    except Exception as e:
        return {**key, "error": f"{type(e).__name__}: {e}", "cost_usd": 0.0}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_run")
    parser.add_argument("--label", required=True)
    parser.add_argument("--limit", type=int, help="only the first N answers")
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--batch", action="store_true", help="grade in one Message Batch, half price")
    parser.add_argument("--yes", action="store_true", help="skip the cost confirmation")
    args = parser.parse_args()

    source = run_path(args.source_run)
    cases = load_cases()
    old_grades = {(g["case_id"], g["level"]): g for g in read_jsonl(source / "grades.jsonl")}
    # Re-grade only answers the assistant actually produced. Answers that failed (scored 0)
    # keep their 0 scores; answers lost to API errors stay out.
    rows = load_rows(source)
    to_grade = [r["answer"] for r in rows if "error" not in r["answer"]]
    kept = [old_grades[(r["case_id"], r["level"])] for r in rows
            if "error" in r["answer"] and not r["answer"].get("api_error")]
    if args.limit:
        to_grade = to_grade[: args.limit]

    print(f"Re-grading {len(to_grade)} answers from {source.name} with the current grader prompt.")
    print(f"Estimated cost: about USD ${config.estimate_cost_usd(len(to_grade), grading_only=True, batch=args.batch):.2f}")
    if not args.yes and input("Go ahead? [y/N] ").strip().lower() != "y":
        print("Cancelled.")
        return

    run_dir = RUNS / f"{datetime.now():%Y%m%d-%H%M}_{args.label}"
    run_dir.mkdir(parents=True, exist_ok=False)
    cfg = json.loads((source / "config.json").read_text())
    cfg.update({
        "label": args.label,
        "started": datetime.now().isoformat(timespec="seconds"),
        "regrade_of": source.name,
        "regrade_git_commit": git("rev-parse", "--short", "HEAD"),
        "regrade_git_dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
        "grader_prompt_version": sha(GRADER_PROMPT_PATH),
        "grader_model": config.GRADER_MODEL,
        "grader_effort": config.GRADER_EFFORT,
        "grader_max_tokens": config.GRADER_MAX_TOKENS,
        "grader_batch": args.batch,
        "limit": args.limit,
    })
    for key in ("finished", "duration_seconds", "aborted"):
        cfg.pop(key, None)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")

    graded_keys = {(a["case_id"], a["level"]) for a in to_grade} | {(g["case_id"], g["level"]) for g in kept}
    with (run_dir / "answers.jsonl").open("w") as f:
        for r in rows:
            if (r["case_id"], r["level"]) in graded_keys:
                f.write(json.dumps(r["answer"]) + "\n")

    lock = threading.Lock()
    grades_file = (run_dir / "grades.jsonl").open("w")
    for g in kept:
        grades_file.write(json.dumps(g) + "\n")
    spent, errors_in_a_row = 0.0, 0
    start = time.time()
    if args.batch:
        for graded in grade_in_batch([(cases[a["case_id"]], a) for a in to_grade]):
            grades_file.write(json.dumps(graded) + "\n")
            spent += graded.get("cost_usd", 0.0)
        print(f"  {len(to_grade)} graded (${spent:.2f})")
    else:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [pool.submit(grade_one, cases[a["case_id"]], a) for a in to_grade]
            for done, future in enumerate(as_completed(futures), start=1):
                graded = future.result()
                with lock:
                    grades_file.write(json.dumps(graded) + "\n")
                    grades_file.flush()
                    spent += graded.get("cost_usd", 0.0)
                errors_in_a_row = errors_in_a_row + 1 if graded.get("api_error") else 0
                if errors_in_a_row >= MAX_API_ERRORS_IN_A_ROW:
                    cfg["aborted"] = f"{errors_in_a_row} API errors in a row: {graded['error']}"
                    print(f"\nStopping: {cfg['aborted']}")
                    for f in futures:
                        f.cancel()
                    break
                if done % 10 == 0 or done == len(to_grade):
                    print(f"  {done}/{len(to_grade)} graded (${spent:.2f} so far)")
    grades_file.close()

    # Answers left ungraded by an abort need a grade record so the run joins cleanly.
    written = {(g["case_id"], g["level"]) for g in read_jsonl(run_dir / "grades.jsonl")}
    with (run_dir / "grades.jsonl").open("a") as f:
        for key in sorted(graded_keys - written):
            f.write(json.dumps({"case_id": key[0], "level": key[1], "error": "not graded (run stopped)",
                                "api_error": True, "cost_usd": 0.0}) + "\n")

    cfg["finished"] = datetime.now().isoformat(timespec="seconds")
    cfg["duration_seconds"] = round(time.time() - start)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")

    print(f"\nRun saved to evals/runs/{run_dir.name}\n")
    summary = summarise(run_dir, write=True)
    if summary["n_api_errors"]:
        print("\nThis run is incomplete, so no spot-check sheet was made.")
        return
    earlier = SPOT_CHECKS / f"{source.name}.csv"
    export_spot_checks(run_dir, exclude=sampled_before(earlier) if earlier.exists() else set())


if __name__ == "__main__":
    main()
