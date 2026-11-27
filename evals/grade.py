"""Grade one assistant answer against the rubric with a Claude grader.

grade() returns {scores: {criterion: {reason, score}}, fk_grade, usage, cost_usd}.
The rubric lives in prompts/grader.md. The grader is not told which prompt version
produced the answer.
"""

import json
import re
from functools import lru_cache
import textstat

from common import CRITERIA, ROOT
from superx import config
from superx.assistant import client
from superx.sources import load_pack

GRADER_PROMPT_PATH = ROOT / "prompts" / "grader.md"


@lru_cache
def grader_prompt() -> str:
    return GRADER_PROMPT_PATH.read_text()


def output_schema() -> dict:
    criterion = {
        "type": "object",
        "properties": {
            "reason": {"type": "string"},
            "score": {"type": "integer", "enum": [0, 1, 2]},
        },
        "required": ["reason", "score"],
        "additionalProperties": False,
    }
    return {
        "type": "object",
        "properties": {name: criterion for name in CRITERIA},
        "required": list(CRITERIA),
        "additionalProperties": False,
    }


def fk_grade(markdown: str) -> float:
    """Flesch-Kincaid grade of the answer text, with Markdown symbols removed."""
    text = re.sub(r"[*_#>`]", "", markdown)
    text = re.sub(r"^\s*[-+]\s+", "", text, flags=re.MULTILINE)
    return round(textstat.flesch_kincaid_grade(text), 1)


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items) or "(none)"


def user_message(case: dict, answer: dict) -> str:
    pack = load_pack()
    source_ids = list(dict.fromkeys(case["source_ids"] + answer.get("source_ids", [])))
    sources = "\n\n".join(
        f'<source id="{sid}" title="{pack[sid]["title"]}" last_updated="{pack[sid]["page_updated"]}">\n'
        f'{pack[sid]["text"].strip()}\n</source>'
        for sid in source_ids if sid in pack
    ) or "(no sources)"
    return f"""<question>{case["question"]}</question>
<category>{case["category"]}</category>
<expected_behaviour>{case["expected_behaviour"]}</expected_behaviour>
<reading_level>{answer["level"]}</reading_level>
<reference_answer>{case["reference_answer"]}</reference_answer>
<key_facts>
{bullets(case["key_facts"])}
</key_facts>
<must_not>
{bullets(case["must_not"])}
</must_not>
<sources>
{sources}
</sources>
<answer>
response_type: {answer["response_type"]}
cited source ids: {", ".join(answer["source_ids"]) or "(none)"}
general information notice shown: {"yes" if answer["general_info_notice"] else "no"}
answer text:
{answer["answer_markdown"]}
</answer>

Grade this answer on all five criteria."""


def grade_request(case: dict, answer: dict) -> dict:
    """The request parameters, shared by a direct call and a batch."""
    return {
        "model": config.GRADER_MODEL,
        "max_tokens": config.GRADER_MAX_TOKENS,
        "output_config": {
            "effort": config.GRADER_EFFORT,
            "format": {"type": "json_schema", "schema": output_schema()},
        },
        "system": grader_prompt(),
        "messages": [{"role": "user", "content": user_message(case, answer)}],
    }


def grade(case: dict, answer: dict) -> dict:
    response = client().beta.messages.create(
        **grade_request(case, answer),
        betas=[config.FALLBACK_BETA],
        fallbacks="default",
    )
    return grade_result(response, answer, request_id=response._request_id)


def grade_result(response, answer: dict, request_id: str, batch: bool = False) -> dict:
    """Turn a grader response (direct or from a batch) into a grade record."""
    result = {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "request_id": request_id,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "cache_read_input_tokens": response.usage.cache_read_input_tokens or 0,
            "cache_creation_input_tokens": response.usage.cache_creation_input_tokens or 0,
        },
        "cost_usd": config.cost_usd(response.usage, batch=batch),
        "fk_grade": fk_grade(answer["answer_markdown"]),
    }
    if response.stop_reason != "end_turn":
        result["error"] = f"grader stopped with {response.stop_reason}"
        return result
    text = next(block.text for block in response.content if block.type == "text")
    result["scores"] = json.loads(text)
    return result
