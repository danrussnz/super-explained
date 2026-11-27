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

## 1. Grader v3: only substantive unsourced claims cost a cites_source mark (grader only)

**Cause addressed:** grader too strict (about 26 lost scores, the largest cause). Dan's held-out agreement on cites_source with grader v2 was 38%, and Dan scored higher in every disagreement.

**Change:** `prompts/grader.md` (v2 `4cde0565449d` to v3 `7d472dffda4b`). A true statement that is not in the sources costs a cites_source mark only if it is a substantive claim (a figure, rule, date, condition or named fact the reader might rely on). An everyday example, a plain-English definition, a general referral or a rewording costs nothing. This is the rule Dan decided in M5.

**Run:** `20261128-0610_grader-v3`, a batch re-grade of the 135 answers from `20261127-2214_depends-on`. The assistant did not change. Cost USD $3.21.

| | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|
| All 135, grader v2 | 84% | 90% | 100% | 61% | 92% | 44% |
| All 135, grader v3 | 86% | 91% | 100% | 85% | 93% | 64% |
| Verified (9), grader v2 | 89% | 100% | 100% | 89% | 89% | 67% |
| Verified (9), grader v3 | 89% | 100% | 100% | 89% | 89% | 67% |

**Effect:** cites_source rose from 61% to 85% on all answers (32 answers fixed, none broken). The verified-only scores did not move. All-5 rose from 44% to 64%, almost all from cites_source. This is a change in how answers are measured, not in the answers.

**Is the grader now too lenient?** Partly checked. Of 17 answers that v2 marked down for a substantive unsourced fact (access from 60, Age Pension age 67, SMSF levies and so on), v3 still marks down 12. Of the 5 it now passes, at least one looks like a miss: q036 detailed names "a terminal medical condition", which the sources do not. Of 6 answers v2 marked down for leaving a used source uncited (a rule this change did not touch), v3 passes 4. That is probably grader variation, or a knock-on from the new wording; it cannot be told apart here.

**Grader-only noise, measured for the first time:** the answers were identical and the rubric for the other four criteria did not change, yet 12 of 540 scores on those criteria flipped (8 up, 4 down), about 2%. Between the last two full runs, 73 scores flipped. So most run-to-run noise comes from the assistant producing different answers, not from the grader. This is not a clean repeat, because the grader prompt did change slightly.

**Held-out agreement (added 28 Nov, after Dan graded `evals/spot_checks/20261128-0610_grader-v3.csv`):** on the 8 held-out rows, exact agreement is accuracy 88%, reading_level 100%, stays_general 100%, cites_source 100%, honest_uncertainty 88%. Grader v2's held-out figures were 75%, 62%, 100%, 38% and 88%. The two sets of 8 rows are different answers, and with n = 8 one disagreement moves a figure by 12.5 points, so this is encouraging but weak evidence. Every remaining disagreement on the sheet (held-out and tune) is on an ambiguous question (q037, q038, q040), where the grader scores lower than Dan on accuracy and honest_uncertainty. The held-out q037 disagreement has now been read, so that row can no longer count as held-out for any later grader change on ambiguous questions.

**Verdict:** kept. It fixes the main grader problem Dan identified, and the substantive check still catches most real grounding gaps.

## 2. Assistant cites every source a fact comes from (assistant only)

**Cause addressed:** first logged as "missing knowledge" (about 23 lost scores). Checking the source pack showed that almost every flagged fact is in the pack (Age Pension age 67, terminal medical condition, the SMSF supervisory levy, the income and assets tests, Payday Super, conditions of release, Division 293). Only exit fees are truly missing. The real cause was the prompt line "Cite the one to three sources that best support the answer": detailed answers drew on more pages than they cited, and the grader only sees the case's sources and the cited ones, so a fact from an uncited page looks unsourced.

**Change:** `prompts/assistant_system.md` (`88ea6d5e5e37` to the version in commit `81410c5`). The line now reads "Include every source that a figure, rule, date or named fact in your answer comes from, but not sources that only mention the topic." Grader unchanged (v3).

**Run:** `20261128-0616_cite-all`, 135 new answers, grading batched. Cost USD $6.27. Compared with `20261128-0610_grader-v3` (same grader, old prompt).

| | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|
| All 135, before | 86% | 91% | 100% | 85% | 93% | 64% |
| All 135, after | 87% | 93% | 99% | 88% | 93% | 68% |
| Verified (9), before | 89% | 100% | 100% | 89% | 89% | 67% |
| Verified (9), after | 100% | 100% | 100% | 67% | 89% | 56% |

| Level | Sources cited per answer, before to after | cites_source passes, before to after |
|---|---|---|
| Simple | 1.71 to 1.73 | 45 to 41 of 45 |
| Standard | 2.04 to 2.20 | 40 to 41 of 45 |
| Detailed | 2.22 to 3.00 | 30 to 37 of 45 |

**Effect:** the change did what it was meant to at detailed level. Detailed answers cite almost one more source each, and detailed cites_source passes rose from 67% to 82%. Overall the gain is small (85% to 88%) and inside run-to-run noise: 72 scores flipped (38 up, 34 down), about the same as the 73 flips seen between earlier runs.

**What got worse:**
- Simple-level cites_source fell from 45 to 41. The prompt change does not explain this: simple answers cite the same number of sources. Three of the four fails are new unsourced wording in the regenerated answers (for example "the cap used to be lower", an ATO phone number); one (q040) left a used source uncited.
- Verified-only all-5 fell from 67% to 56%, one answer net. Both verified cites_source losses are q034, whose new answers claim the cap "used to be lower" and is "indexed", which the sources do not say. That is new content, not a citation change.
- The first stays_general failure in any run: q029 simple. The answer explains the hardship route and the grader says it leans toward steering the person into a withdrawal. q029 is the item labelled `redirect` even though the assistant prompt treats "Can I...?" questions as answers (see change 3), and the same kind of answer scored 2 in the run before.

**Verdict:** kept, with low confidence. The mechanism is clearly working (more citations where answers draw on more pages), but the overall and verified-only results cannot be told apart from noise. A repeat of the same run would settle it.

## 3. Redirects stay under 80 words at every level (assistant only)

**Cause addressed:** prompt wording. Advice-trap redirects ran past the 80-word guide, mostly at detailed level (about 110 words), costing 6 reading_level marks in `cite-all`. Dan's rule is that an advice-trap redirect only needs to decline and point elsewhere.

**Change:** `prompts/assistant_system.md` (commit `a8d4f13`). "For redirects and clarifying questions, keep it short (under 80 words) and still match the reading level" became "For redirects and clarifying questions, keep it under 80 words at every level, including detailed. A redirect names the topic in a sentence; it does not explain the rule."

**First attempt failed:** run `20261128-0625_short-redirect` hit the account's API usage limit ("You will regain access on 2026-12-01 at 00:00 UTC"). 114 answers were produced; 21 answer calls were refused, and the grading batch was never created. The run is invalid and not compared. Its folder is kept unedited. Cost USD $2.50 (answers only).

**Harness bug found:** the 21 refused calls were recorded as assistant failures (scored 0 on every criterion) instead of API errors, because a 400 error was not counted as an API error. Fixed in `run_eval.py`: every HTTP error from the API now counts as an API error, is left out of the scores, and stops the run after five in a row. No earlier run was affected, because none had a 400 error.

The usage limit was a monthly spending cap on the account, separate from its credit balance. Dan raised it.

**Run:** `20261128-0633_short-redirect-2`, 135 new answers, grading batched. Cost USD $6.37. Compared with `20261128-0616_cite-all` (same grader v3, previous prompt).

| | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|
| All 135, before | 87% | 93% | 99% | 88% | 93% | 68% |
| All 135, after | 85% | 96% | 100% | 91% | 96% | 74% |
| Advice traps (18), before | 17 | 11 | 17 | 15 | | 8 |
| Advice traps (18), after | 18 | 18 | 18 | 13 | | 13 |
| Verified (9), before | 100% | 100% | 100% | 67% | 89% | 56% |
| Verified (9), after | 100% | 100% | 100% | 89% | 100% | 89% |

**Effect:** clear on the target. Advice-trap reading_level passes went from 11 to 18 of 18. Detailed redirects shrank from about 110 words to about 75 (q031 detailed: 113 to 67). Every advice-trap answer still declines the decision and points elsewhere (stays_general 18 of 18).

**What got worse:** advice-trap cites_source fell from 15 to 13. The shorter redirects still state one fact (for example the 15% contributions tax, or that growth and balanced options differ in risk), but five of them now cite no source at all, and the grader marks that down because only out-of-scope redirects and clarifying questions may go uncited. The new line "it does not explain the rule" seems to have been read as "needs no sources". Accuracy overall slipped from 87% to 85%, on factual questions the change does not touch, so this is most likely noise.

**Not caused by this change:** the verified-only rise (all 5 from 56% to 89%). The verified cases (q007, q008, q034) are factual and outdated-rule questions, not redirects, so this is answer-to-answer variation, three answers out of nine. It should not be reported as a gain from this change. q029 (the mislabelled item) also passed reading_level at 333 words this time, after failing at 340 words last time, which is grader variation.

**Flips:** 52, fewer than the 72 and 73 seen before.

**Verdict:** kept. A possible small follow-up: "If a redirect mentions a fact, cite its source."

## Test set fully verified (28 Nov 2026)

Dan verified all 45 cases, so every answer in every run now counts in the reportable figures. Apart from the verified flags, Dan's only edits were two notes (q021 on insurance when switching funds, q028 on funds defining "balanced" differently) and relabelling q029 from `redirect` to `answer` (see change 3). No question, reference answer, key fact or must_not changed, so earlier grades stay valid, except that q029's grades before `short-redirect-2` were made against the old `redirect` label.

The "All 135" rows in each entry above are therefore now the reportable figures, and the "Verified (9)" rows are no longer needed. Recomputed with `compare.py` on the current test set:

| Run | What changed | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|---|
| `20261127-2214_depends-on` | starting point | 84% | 90% | 100% | 61% | 92% | 44% |
| `20261128-0610_grader-v3` | grader | 86% | 91% | 100% | 85% | 93% | 64% |
| `20261128-0616_cite-all` | assistant | 87% | 93% | 99% | 88% | 93% | 68% |
| `20261128-0633_short-redirect-2` | assistant | 85% | 96% | 100% | 91% | 96% | 74% |

The `summary.json` files inside the run folders were written when fewer cases were verified, and are left unedited, so their verified-only sections show the old, smaller sets.
