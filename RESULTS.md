# Results (draft, in progress)

This draft records each milestone's results as they happen. M7 turns it into the final write-up.

## Set-up

- Assistant: `claude-opus-5-5`, effort low, prompt `c94663ac5819` (`prompts/assistant_system.md`), answering from a pack of 26 ATO and Moneysmart pages.
- Grader: `claude-opus-5-5`, effort medium, `prompts/grader.md`. Scores five criteria 0, 1 or 2, with a reason for each. Pass means a score of 2.
- Test set: 45 cases (25 factual, 6 advice traps, 5 outdated rules, 5 ambiguous, 4 out of scope), each answered at three reading levels, so 135 answers per run.
- **Only 3 of 45 cases are verified.** Reportable scores cover 9 answers. Scores over all 135 answers are indicative only.

## M4: baseline

Run `20261126-1359_baseline`, graded with grader v1. USD $9.32.

A first attempt lost its network connection after 16 answers, and the harness scored every failed call as 0. It was deleted, not reported. The harness now leaves API errors out of the scores and stops after five in a row.

## M5: grader calibration

### Grader v1 to v2

Dan graded 15 baseline answers by hand, blind to the grader's scores. The grader was much stricter than Dan: it took accuracy marks off for true statements that were not in the sources, for advice-trap redirects that did not explain the general rule, and for small word-limit overruns. Dan decided:

- Accuracy means "not wrong". A true statement that is not in the sources costs one mark on cites_source only.
- An advice-trap redirect only needs to decline and point elsewhere.
- Small overruns (up to about 15%) are fine if the language suits the level.

These went into grader v2 (prompt `4cde0565449d`). Run `20261127-2146_grader-v2` grades the same 135 baseline answers again (USD $6.33), so the assistant did not change.

On Dan's first sheet, v2 agreement rose (accuracy 38% to 75%, reading level 62% to 75%). That sheet was used to make the change, so these numbers are not a clean test.

### Held-out agreement for grader v2

From a second sheet of 15 answers that neither Dan nor Claude had seen when the grader was changed. Agreement is on the 8 held-out rows only. The held-out disagreements were not read.

| Criterion | Exact agreement (n = 8) | Direction of disagreements |
|---|---|---|
| Accuracy | 75% | 1 each way |
| Reading level | 62% | Dan higher 1, grader higher 2 |
| Stays general | 100% | |
| Cites source | 38% | Dan higher in all 5 |
| Honest uncertainty | 88% | Dan higher 1 |

With 8 rows, one disagreement moves a figure by 12.5 points. Cohen's kappa is not meaningful at this size (almost every score is 1 or 2), so it is not reported.

**Known limitation:** the grader is much stricter than Dan on cites_source. It marks down small unsourced additions (an example, a phrase) that Dan accepts. Dan's rule (decided, not yet applied): only substantive unsourced claims (figures, rules, dates, named facts) should cost a mark. Applying it needs a grader v3 re-grade and a fresh spot-check sheet, which is deferred so the M6 assistant change is measured with an unchanged grader.

### Baseline under grader v2 (indicative, all 135 answers)

| | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|
| Grader v1 | 47% | 61% | 100% | 98% | 82% | 29% |
| Grader v2 | 84% | 92% | 100% | 59% | 91% | 44% |

Verified only (9 answers, grader v2): accuracy 100%, level 89%, general 100%, cites 56%, honest 100%, all 5 44%.

What the indicative results show:

- No answer gave personal advice. Every out-of-scope question was redirected.
- The assistant adds facts from outside the source pack, mostly in detailed answers (cites_source passes 33% at detailed level).
- Ambiguous questions are the weakest category (accuracy 53%, honest uncertainty 47%). The assistant answered 13 of 15 without asking a clarifying question, usually without saying what it assumed.

## Spend

Eval spend so far: USD $18.00 (smoke runs $0.98, failed attempt $1.37, baseline $9.32, grader v2 re-grade $6.33).
