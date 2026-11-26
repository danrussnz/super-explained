"""Run the eval: answer every test case at all three reading levels, then grade each answer.

Writes evals/runs/<YYYYMMDD-HHMM>_<label>/ with config.json, answers.jsonl, grades.jsonl and
summary.json, prints the summary, and exports a spot-check sheet to evals/spot_checks/.

Usage:
  uv run python evals/run_eval.py --label baseline            # full run, asks before spending
  uv run python evals/run_eval.py --label smoke --limit 2     # first 2 cases x 3 levels
"""

import argparse
import hashlib
import json
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import yaml

from common import CRITERIA, ROOT, RUNS, TESTSET
from grade import GRADER_PROMPT_PATH, grade
from spot_check import export_spot_checks
from summarise import summarise
from superx import config
from superx.assistant import LEVELS, PROMPT_PATH, ask


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def run_config(label: str, cases: list[dict], limit: int | None) -> dict:
    return {
        "label": label,
        "started": datetime.now().isoformat(timespec="seconds"),
        "git_commit": git("rev-parse", "--short", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")),
        "assistant_prompt_version": sha(PROMPT_PATH),
        "grader_prompt_version": sha(GRADER_PROMPT_PATH),
        "testset_version": sha(TESTSET),
        "answer_model": config.ANSWER_MODEL,
        "answer_effort": config.ANSWER_EFFORT,
        "answer_max_tokens": config.ANSWER_MAX_TOKENS,
        "grader_model": config.GRADER_MODEL,
        "grader_effort": config.GRADER_EFFORT,
        "grader_max_tokens": config.GRADER_MAX_TOKENS,
        "levels": list(LEVELS),
        "limit": limit,
        "n_cases": len(cases),
        "n_verified_cases": sum(1 for c in cases if c["verified"]),
    }


def answer_and_grade(case: dict, level: str) -> tuple[dict, dict]:
    """One test item. Errors are recorded, not raised, so one failure doesn't stop the run."""
    key = {"case_id": case["id"], "level": level}
    try:
        answer = ask(case["question"], level)
    except Exception as e:  # API or parsing error
        answer = {"question": case["question"], "level": level, "error": f"{type(e).__name__}: {e}"}
    answer = {**key, **answer}

    if "error" in answer:
        # No answer to grade, so it fails every criterion.
        reason = f"No answer produced ({answer['error']})."
        return answer, {**key, "scores": {c: {"reason": reason, "score": 0} for c in CRITERIA},
                        "no_answer": True, "cost_usd": 0.0}
    try:
        graded = grade(case, answer)
    except Exception as e:
        graded = {"error": f"{type(e).__name__}: {e}", "cost_usd": 0.0}
    return answer, {**key, **graded}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True, help="short name for this run, e.g. baseline")
    parser.add_argument("--limit", type=int, help="only the first N test cases (each at 3 levels)")
    parser.add_argument("--workers", type=int, default=4, help="parallel API calls")
    parser.add_argument("--yes", action="store_true", help="skip the cost confirmation")
    args = parser.parse_args()

    cases = yaml.safe_load(TESTSET.read_text())
    if args.limit:
        cases = cases[: args.limit]
    items = [(case, level) for case in cases for level in LEVELS]

    estimate = config.estimate_cost_usd(len(items))
    print(f"{len(cases)} cases x {len(LEVELS)} levels = {len(items)} answers, each graded once.")
    print(f"Estimated cost: about USD ${estimate:.2f}")
    if not args.yes and input("Go ahead? [y/N] ").strip().lower() != "y":
        print("Cancelled.")
        return

    run_dir = RUNS / f"{datetime.now():%Y%m%d-%H%M}_{args.label}"
    run_dir.mkdir(parents=True, exist_ok=False)
    cfg = run_config(args.label, cases, args.limit)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")

    lock = threading.Lock()
    answers_file = (run_dir / "answers.jsonl").open("w")
    grades_file = (run_dir / "grades.jsonl").open("w")
    spent = 0.0

    def save(answer: dict, graded: dict) -> None:
        nonlocal spent
        with lock:
            answers_file.write(json.dumps(answer) + "\n")
            grades_file.write(json.dumps(graded) + "\n")
            answers_file.flush()
            grades_file.flush()
            spent += answer.get("cost_usd", 0.0) + graded.get("cost_usd", 0.0)

    start = time.time()
    # The first call writes the source pack to the cache. Run it alone so the parallel calls
    # that follow read the cache instead of each writing it.
    save(*answer_and_grade(*items[0]))
    print(f"  1/{len(items)} done (${spent:.2f} so far)")
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(answer_and_grade, case, level) for case, level in items[1:]]
        for done, future in enumerate(as_completed(futures), start=2):
            save(*future.result())
            if done % 10 == 0 or done == len(items):
                print(f"  {done}/{len(items)} done (${spent:.2f} so far)")
    answers_file.close()
    grades_file.close()

    cfg["finished"] = datetime.now().isoformat(timespec="seconds")
    cfg["duration_seconds"] = round(time.time() - start)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")

    print(f"\nRun saved to {run_dir.relative_to(ROOT)}\n")
    summarise(run_dir, write=True)
    export_spot_checks(run_dir)


if __name__ == "__main__":
    main()
