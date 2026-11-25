"""Model settings and prices. This is the only place they are defined."""

# Answering model (PLAN.md section 3).
ANSWER_MODEL = "claude-opus-5-5"
ANSWER_EFFORT = "low"
ANSWER_MAX_TOKENS = 16000

# Grading model, used from M4.
GRADER_MODEL = "claude-opus-5-5"
GRADER_EFFORT = "medium"
GRADER_MAX_TOKENS = 16000

# Server-side refusal fallback (beta). "default" lets the API pick the fallback model.
FALLBACK_BETA = "server-side-fallback-2026-07-01"

# USD per million tokens for claude-opus-5-5.
PRICE_PER_MTOK = {
    "input": 4.00,
    "output": 20.00,
    "cache_read": 0.20,
    "cache_write": 5.00,  # 5-minute cache write, 1.25x input
}


def cost_usd(usage) -> float:
    """Estimate the cost of one call from the API's usage object."""
    p = PRICE_PER_MTOK
    total = (
        usage.input_tokens * p["input"]
        + usage.output_tokens * p["output"]
        + (usage.cache_read_input_tokens or 0) * p["cache_read"]
        + (usage.cache_creation_input_tokens or 0) * p["cache_write"]
    )
    return total / 1_000_000
