# Eval log

One entry per change, in order, including changes that made things worse. Each entry says what changed, whether it touched the assistant, the grader or only the harness, which runs were compared, and what happened.

## Starting point (28 Nov 2026)

Latest full run: `20261127-2214_depends-on` (assistant prompt `88ea6d5e5e37`, grader v2 `4cde0565449d`). Of 675 criterion scores (135 answers x 5), 97 were below full marks. Grouped by cause, using the grader's reasons and the tune rows of Dan's grader-v2 spot-check sheet (held-out rows not read):

| Cause | Scores lost | Main pattern |
|---|---|---|
| Grader too strict | ~26 | cites_source marked down for small unsourced phrases (an example, a definition, a referral) that Dan accepts; accuracy marked down on ambiguous questions for a missing assumption, which honest_uncertainty already covers |
| Missing knowledge | ~23 | Substantive facts not in the source pack (access from 60, Age Pension age 67, hardship and terminal illness release, SMSF levies), or a used source left uncited |
| Prompt wording | ~18 | The assistant prompt itself supplies "Moneysmart has guidance on choosing a financial adviser", which no source says (8); advice-trap redirects run over 80 words (5); "as of [last updated]" mislabels financial-year figures (5) |
| Bad test item or noise | ~13 | Minor omissions at simple level of details a 120-word answer cannot hold |
| Ambiguous questions | ~6 | q037 and q040 still do not say what they assumed |
| Guardrail too strict or loose | 0 | No personal advice given; every out-of-scope question redirected |

Only 3 of 45 cases are verified, so verified-only scores rest on 9 answers. Run-to-run noise is large (73 pass/not-pass flips between the last two runs with no overall change).

## 0. Grading through the Message Batches API (harness only)

**Change:** `run_eval.py --batch` and `regrade.py --batch` send grader calls as one Message Batch, at half price. Same model, prompt, effort and output schema. The only request difference is that a batch cannot use the refusal fallback; none of the 832 calls so far had refused. Answering stays as direct calls, because it depends on the cached source pack and cache hits inside a batch are not guaranteed.

**Why:** grading is about 70% of each run's cost ($6.49 of $9.37). The budget cap was raised from $30 to $60 at the same time.

**Check:** smoke runs only (1 case, 3 answers). Batch grading cost $0.08 for 3 answers; a 1-answer re-grade cost $0.06 direct and $0.03 batched. Not checked: whether batched grades differ from direct grades on the same answers. They should not, since the request is the same, but this was not measured.

**Spend:** $0.53 (smoke runs, including one that crashed on a bug before grading: `20261128-0551_smoke-batch`, kept unedited).
