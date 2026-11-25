"""Ask Claude one super question and print the answer, token usage and cost.

Usage: uv run python scripts/ask.py ["your question"] [--level simple|standard|detailed]
"""

import argparse
import os
import sys
from pathlib import Path

import anthropic
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from superx import config  # noqa: E402

DEFAULT_QUESTION = "What is the super guarantee, and how much does my employer have to pay?"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION)
    parser.add_argument("--level", default="standard", choices=["simple", "standard", "detailed"])
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key.")

    system_prompt = (ROOT / "prompts" / "assistant_system.md").read_text()
    client = anthropic.Anthropic()

    response = client.beta.messages.create(
        model=config.ANSWER_MODEL,
        max_tokens=config.ANSWER_MAX_TOKENS,
        output_config={"effort": config.ANSWER_EFFORT},
        betas=[config.FALLBACK_BETA],
        fallbacks="default",
        system=system_prompt,
        messages=[
            {
                "role": "user",
                "content": f"Reading level: {args.level}\n\nQuestion: {args.question}",
            }
        ],
    )

    if response.stop_reason == "refusal":
        sys.exit(f"The model declined to answer (stop_reason: refusal). Request id: {response._request_id}")

    answer = "".join(block.text for block in response.content if block.type == "text")

    print(f"Question ({args.level}): {args.question}\n")
    print(answer)
    print("\n---")
    print(f"model: {response.model}  stop_reason: {response.stop_reason}")
    u = response.usage
    print(f"tokens: {u.input_tokens} in, {u.output_tokens} out (includes thinking)")
    print(f"estimated cost: USD ${config.cost_usd(u):.4f}")


if __name__ == "__main__":
    main()
