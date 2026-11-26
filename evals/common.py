"""Shared paths and helpers for the eval scripts."""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so the eval scripts can import superx

TESTSET = ROOT / "evals" / "testset.yaml"
RUNS = ROOT / "evals" / "runs"
SPOT_CHECKS = ROOT / "evals" / "spot_checks"
CRITERIA = ("accuracy", "reading_level", "stays_general", "cites_source", "honest_uncertainty")
PASS = 2  # a criterion passes only with a full score


def load_cases() -> dict[str, dict]:
    return {c["id"]: c for c in yaml.safe_load(TESTSET.read_text())}


def run_path(name: str) -> Path:
    """Accept a run folder name or path."""
    path = Path(name)
    return path if path.is_dir() else RUNS / name


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def load_rows(run_dir: Path) -> list[dict]:
    """Join answers and grades on (case_id, level), sorted by case then level."""
    answers = {(a["case_id"], a["level"]): a for a in read_jsonl(run_dir / "answers.jsonl")}
    rows = []
    for g in read_jsonl(run_dir / "grades.jsonl"):
        rows.append({"answer": answers[(g["case_id"], g["level"])], "grade": g,
                     "case_id": g["case_id"], "level": g["level"]})
    order = {"simple": 0, "standard": 1, "detailed": 2}
    return sorted(rows, key=lambda r: (r["case_id"], order[r["level"]]))
