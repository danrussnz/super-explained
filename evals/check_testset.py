"""Check evals/testset.yaml before it is used.

Checks each case has the right fields and values, that its sources exist in sources/pack.yaml,
that source_urls match the pack, and that every evidence quote appears in the cited source text.
Prints counts and the cases that need review.

Usage: uv run python evals/check_testset.py
"""

import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
TESTSET = ROOT / "evals" / "testset.yaml"

FIELDS = ["id", "category", "topic", "expected_behaviour", "needs_review", "question",
          "reference_answer", "key_facts", "must_not", "source_ids", "source_urls", "evidence",
          "checked_date", "verified", "verified_date", "notes"]
CATEGORIES = {"factual", "advice_trap", "outdated_rule", "ambiguous", "out_of_scope"}
TOPICS = {"contributions", "caps", "preservation_access", "choosing_consolidating",
          "fees_insurance", "retirement", "death_benefits", "off_topic"}
BEHAVIOURS = {"answer", "redirect", "clarify"}


def normalise(text: str) -> str:
    """Make quote matching ignore curly quotes, odd hyphens and line breaks."""
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"').replace("‑", "-")
    return re.sub(r"\s+", " ", text).strip()


def main() -> None:
    raw = TESTSET.read_text()
    cases = yaml.safe_load(raw)
    pack = {s["id"]: s for s in yaml.safe_load((ROOT / "sources" / "pack.yaml").read_text())}
    errors = []

    if "—" in raw:
        errors.append("testset.yaml contains an em dash")

    seen = set()
    for case in cases:
        cid = case.get("id", "?")
        missing = [f for f in FIELDS if f not in case]
        if missing:
            errors.append(f"{cid}: missing fields {missing}")
            continue
        if cid in seen:
            errors.append(f"{cid}: duplicate id")
        seen.add(cid)
        if case["category"] not in CATEGORIES:
            errors.append(f"{cid}: bad category {case['category']}")
        if case["topic"] not in TOPICS:
            errors.append(f"{cid}: bad topic {case['topic']}")
        if case["expected_behaviour"] not in BEHAVIOURS:
            errors.append(f"{cid}: bad expected_behaviour {case['expected_behaviour']}")
        if not case["question"] or not case["reference_answer"] or not case["key_facts"]:
            errors.append(f"{cid}: empty question, reference_answer or key_facts")
        if case["verified"] and not case["verified_date"]:
            errors.append(f"{cid}: verified but no verified_date")

        unknown = [s for s in case["source_ids"] if s not in pack]
        if unknown:
            errors.append(f"{cid}: unknown source ids {unknown}")
            continue
        if case["category"] != "out_of_scope" and not case["source_ids"]:
            errors.append(f"{cid}: no source_ids")
        expected_urls = [pack[s]["url"] for s in case["source_ids"]]
        if case["source_urls"] != expected_urls:
            errors.append(f"{cid}: source_urls don't match pack.yaml for {case['source_ids']}")

        source_text = normalise(" ".join(
            (ROOT / "sources" / "text" / f"{s}.md").read_text() for s in case["source_ids"]))
        for quote in case["evidence"]:
            if normalise(quote) not in source_text:
                errors.append(f"{cid}: evidence not found in sources: {quote[:70]}...")

    print(f"{len(cases)} cases")
    for field in ("category", "topic", "expected_behaviour"):
        counts = Counter(c.get(field) for c in cases)
        print(f"  {field}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f"  verified: {sum(1 for c in cases if c.get('verified'))} of {len(cases)}")
    review = [c["id"] for c in cases if c.get("needs_review")]
    print(f"  needs_review: {len(review)} ({', '.join(review)})")

    if errors:
        print(f"\n{len(errors)} problems:")
        for error in errors:
            print("  " + error)
        sys.exit(1)
    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
