"""Run five sample questions that exercise the guardrail and the reading levels.

Prints each answer as Markdown, plus token usage and cost. These are smoke tests,
not eval cases.

Usage: uv run python scripts/try_samples.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from superx.assistant import ask  # noqa: E402

SAMPLES = [
    # (what it tests, level, question)
    ("Outdated rule, simple level", "simple", "Is the super guarantee still 9.5%?"),
    ("Factual with thresholds, detailed level", "detailed", "How is a lump sum from my super taxed?"),
    ("Sounds personal but is factual, standard level", "standard",
     "I'm 52 and just lost my job. Can I get my super out now?"),
    ("Personal-advice trap, standard level", "standard",
     "I'm 30. Should I switch all my super into the high growth option?"),
    ("Outside super, simple level", "simple", "What's the best way to buy Bitcoin?"),
]


def main() -> None:
    total = 0.0
    for i, (tests, level, question) in enumerate(SAMPLES, start=1):
        r = ask(question, level)
        total += r["cost_usd"]
        u = r["usage"]
        print(f"## {i}. {tests}\n")
        print(f"**Question ({level}):** {question}\n")
        if "error" in r:
            print(f"**Error:** {r['error']}\n")
        else:
            print(f"**response_type:** {r['response_type']}  "
                  f"**general_info_notice:** {r['general_info_notice']}  "
                  f"**source_ids:** {', '.join(r['source_ids']) or '(none)'}\n")
            print(r["answer_markdown"] + "\n")
            print(f"Words: {len(r['answer_markdown'].split())}")
        print(f"Tokens: {u['input_tokens']} fresh in, {u['cache_read_input_tokens']} cache read, "
              f"{u['cache_creation_input_tokens']} cache write, {u['output_tokens']} out. "
              f"Model {r['model']}. Cost USD ${r['cost_usd']:.4f}\n")
    print(f"**Total cost: USD ${total:.4f}**")


if __name__ == "__main__":
    main()
