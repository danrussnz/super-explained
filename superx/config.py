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


# Rough tokens per call, for the cost estimate run_eval.py shows before a run.
# Measured on the 26 Nov 2026 smoke run (6 answers), rounded up a little.
EST_TOKENS_PER_ANSWER = {"input": 50, "cache_read": 53100, "output": 600}
EST_TOKENS_PER_GRADE = {"input": 8500, "output": 1200}
EST_CACHE_WRITE_TOKENS = 53100  # once per run, when the source pack is first cached


# The Message Batches API charges half price. Only grading uses it: answers rely on the
# cached source pack, and cache hits inside a batch are not guaranteed.
BATCH_DISCOUNT = 0.5


def estimate_cost_usd(n_answers: int, grading_only: bool = False, batch: bool = False) -> float:
    p = PRICE_PER_MTOK
    a, g = EST_TOKENS_PER_ANSWER, EST_TOKENS_PER_GRADE
    per_grade = g["input"] * p["input"] + g["output"] * p["output"]
    if batch:
        per_grade *= BATCH_DISCOUNT
    if grading_only:
        return n_answers * per_grade / 1_000_000
    per_answer = a["input"] * p["input"] + a["cache_read"] * p["cache_read"] + a["output"] * p["output"]
    once = EST_CACHE_WRITE_TOKENS * p["cache_write"]
    return (n_answers * (per_answer + per_grade) + once) / 1_000_000


def cost_usd(usage, batch: bool = False) -> float:
    """Estimate the cost of one call from the API's usage object."""
    p = PRICE_PER_MTOK
    total = (
        usage.input_tokens * p["input"]
        + usage.output_tokens * p["output"]
        + (usage.cache_read_input_tokens or 0) * p["cache_read"]
        + (usage.cache_creation_input_tokens or 0) * p["cache_write"]
    )
    return total / 1_000_000 * (BATCH_DISCOUNT if batch else 1)
