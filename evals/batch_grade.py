"""Grade many answers in one Message Batch, at half the price of direct calls.

The grader request is the same as a direct call (see grade.grade_request), except that a
batch cannot use the refusal fallback. No grader call has refused so far.
Most batches finish within an hour.
"""

import time

from grade import grade_request, grade_result
from superx.assistant import client

POLL_SECONDS = 30


def custom_id(answer: dict) -> str:
    return f"{answer['case_id']}-{answer['level']}"


def grade_in_batch(pairs: list[tuple[dict, dict]]) -> list[dict]:
    """Grade (case, answer) pairs. Returns one grade record per answer, in no fixed order."""
    answers = {custom_id(a): a for _, a in pairs}
    batch = client().messages.batches.create(requests=[
        {"custom_id": custom_id(answer), "params": grade_request(case, answer)}
        for case, answer in pairs
    ])
    print(f"  Batch {batch.id} submitted with {len(pairs)} grading requests.")

    start = time.time()
    while batch.processing_status != "ended":
        time.sleep(POLL_SECONDS)
        batch = client().messages.batches.retrieve(batch.id)
        c = batch.request_counts
        print(f"  {round(time.time() - start)}s: {c.succeeded} done, {c.errored} errored, "
              f"{c.processing} still processing")

    records = []
    for item in client().messages.batches.results(batch.id):
        answer = answers[item.custom_id]
        key = {"case_id": answer["case_id"], "level": answer["level"]}
        outcome = item.result
        if outcome.type == "succeeded":
            try:
                graded = grade_result(outcome.message, answer, request_id=f"{batch.id}/{item.custom_id}",
                                      batch=True)
            except Exception as e:  # for example the output was not valid JSON
                graded = {"error": f"{type(e).__name__}: {e}", "cost_usd": 0.0}
        else:
            # Errored, cancelled or expired: the grade was never produced, like an API error.
            detail = getattr(getattr(outcome, "error", None), "error", None)
            graded = {"error": f"batch result {outcome.type}: {detail}", "api_error": True, "cost_usd": 0.0}
        records.append({**key, **graded})
    return records
