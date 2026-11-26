"""Answer one super question at a reading level, from the source pack.

ask() returns a dict with the parsed answer plus usage and cost, so the app and
the eval harness share one code path.
"""

import json
from functools import lru_cache
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from superx import config
from superx.sources import load_pack, sources_block

ROOT = Path(__file__).resolve().parent.parent
PROMPT_PATH = ROOT / "prompts" / "assistant_system.md"
LEVELS = ("simple", "standard", "detailed")


@lru_cache
def system_prompt() -> str:
    return PROMPT_PATH.read_text().replace("{{SOURCES}}", sources_block())


def output_schema() -> dict:
    """The JSON shape the model must return. source_ids is limited to known ids,
    so the model cannot invent a source."""
    return {
        "type": "object",
        "properties": {
            "response_type": {"type": "string", "enum": ["answer", "redirect", "clarify"]},
            "answer_markdown": {"type": "string"},
            "source_ids": {"type": "array", "items": {"type": "string", "enum": sorted(load_pack())}},
            "general_info_notice": {"type": "boolean"},
        },
        "required": ["response_type", "answer_markdown", "source_ids", "general_info_notice"],
        "additionalProperties": False,
    }


@lru_cache
def client() -> anthropic.Anthropic:
    load_dotenv(ROOT / ".env")
    return anthropic.Anthropic()


def ask(question: str, level: str = "standard") -> dict:
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")

    response = client().beta.messages.create(
        model=config.ANSWER_MODEL,
        max_tokens=config.ANSWER_MAX_TOKENS,
        betas=[config.FALLBACK_BETA],
        fallbacks="default",
        output_config={
            "effort": config.ANSWER_EFFORT,
            "format": {"type": "json_schema", "schema": output_schema()},
        },
        # The instructions and the whole source pack are one stable, cached prefix.
        system=[{"type": "text", "text": system_prompt(), "cache_control": {"type": "ephemeral"}}],
        # Only the level and question change between calls, so they go after the cache.
        messages=[{"role": "user", "content": f"Reading level: {level}\n\nQuestion: {question}"}],
    )

    result = {
        "question": question,
        "level": level,
        "model": response.model,
        "stop_reason": response.stop_reason,
        "request_id": response._request_id,
        "usage": {
            "input_tokens": response.usage.input_tokens,
            "output_tokens": response.usage.output_tokens,
            "cache_read_input_tokens": response.usage.cache_read_input_tokens or 0,
            "cache_creation_input_tokens": response.usage.cache_creation_input_tokens or 0,
        },
        "cost_usd": config.cost_usd(response.usage),
    }

    if response.stop_reason == "refusal":
        result["error"] = "The model declined to answer this question."
        return result
    if response.stop_reason == "max_tokens":
        result["error"] = "The answer was cut off (hit max_tokens)."
        return result

    text = next(block.text for block in response.content if block.type == "text")
    answer = json.loads(text)
    pack = load_pack()
    answer["sources"] = [
        {"id": sid, "title": pack[sid]["title"], "url": pack[sid]["url"], "publisher": pack[sid]["publisher"],
         "page_updated": pack[sid]["page_updated"]}
        for sid in answer["source_ids"]
        if sid in pack
    ]
    result.update(answer)
    return result
