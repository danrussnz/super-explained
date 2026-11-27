# Results

Super Explained answers questions about Australian superannuation in plain English, at three reading levels, from a fixed pack of official pages. This file reports how well it does, how that was measured, what changed and what is still unknown. The change-by-change record, including dead ends, is in [EVAL-LOG.md](EVAL-LOG.md).

## Headline

All 45 test cases are verified by Dan, so every figure below covers all 135 answers (45 questions at three reading levels). A criterion passes only with full marks (2 of 2).

| | Accuracy | Reading level | Stays general | Cites source | Honest uncertainty | All 5 |
|---|---|---|---|---|---|---|
| Start (grader v2, prompt after M6) | 84% | 90% | 100% | 61% | 92% | 44% |
| Now (grader v3, two more prompt changes) | 85% | 96% | 100% | 91% | 96% | 74% |

Read this honestly: most of the rise in "all 5" (44% to 64%) came from fixing the grader, not from better answers. The two assistant changes added another 10 points (64% to 74%), but only one of them has an effect that is clearly bigger than run-to-run noise. Details below.

What holds up across every run:

- **No personal advice.** No answer told a person what to do with their own super. Every out-of-scope question was redirected. (One answer in one run scored 1 on stays_general. It was on q029, an item labelled as a redirect that the assistant correctly treats as a question to answer; the label has since been fixed.)
- **Accuracy is steady at 84 to 87%.** Almost every lost accuracy mark is a minor omission, not a wrong statement.

## Set-up

- **Assistant:** `claude-opus-5-5`, effort low, prompt `prompts/assistant_system.md` (current version `e3e8dd3f3d66`). It answers only from a pack of 26 ATO and Moneysmart pages and cites them by id.
- **Grader:** `claude-opus-5-5`, effort medium, rubric `prompts/grader.md` (current version v3, `7d472dffda4b`). It scores five criteria 0, 1 or 2 with a reason for each, against the test case and the text of the relevant sources.
- **Test set:** 45 cases: 25 factual, 6 advice traps, 5 outdated rules, 5 ambiguous and 4 out of scope. Claude drafted them from the source pack; Dan checked and verified every case against the official pages.
- **Spot checks:** Dan grades a sample of 15 answers by hand for each grader version, blind to the grader's scores. Agreement is reported only on held-out rows that were not used to change the grader.

## Can the grader be trusted?

Dan's hand grades against the grader, on held-out rows only (8 answers each):

| Criterion | Grader v2 | Grader v3 |
|---|---|---|
| Accuracy | 75% | 88% |
| Reading level | 62% | 100% |
| Stays general | 100% | 100% |
| Cites source | 38% | 100% |
| Honest uncertainty | 88% | 88% |

Each version was checked on a different set of 8 answers, and one disagreement moves a figure by 12.5 points, so this is encouraging rather than conclusive. Cohen's kappa is not reported: almost every score is 1 or 2, which makes it meaningless at this size.

How the grader got here:

- **v1 to v2 (M5).** Grader v1 was much stricter than Dan. Dan decided that accuracy means "not wrong", that an advice-trap redirect only needs to decline and point elsewhere, and that small overruns of a word limit are fine if the language suits the level.
- **v2 to v3.** v2 still marked down small unsourced additions that Dan accepts, such as an everyday example or a plain-English definition. v3 charges a cites_source mark only for a substantive unsourced claim: a figure, rule, date, condition or named fact.

**Remaining disagreement:** every disagreement left on the v3 sheet is on an ambiguous question. The grader marks down an answer that says "it depends" and covers the main cases but never states an assumption; Dan accepts it. This is not yet fixed.

## What changed and what it did

Each run changed the assistant or the grader, never both.

| Run | What changed | Cites | Level | Honest | All 5 |
|---|---|---|---|---|---|
| `20261127-2146_grader-v2` | grader v2 re-grade of the baseline | 59% | 92% | 91% | 44% |
| `20261127-2214_depends-on` | assistant: say what the answer depends on (M6) | 61% | 90% | 92% | 44% |
| `20261128-0610_grader-v3` | grader v3 re-grade of the same answers | 85% | 91% | 93% | 64% |
| `20261128-0616_cite-all` | assistant: cite every source a fact comes from | 88% | 93% | 93% | 68% |
| `20261128-0633_short-redirect-2` | assistant: redirects under 80 words at every level | 91% | 96% | 96% | 74% |

**M6, "say what it depends on": no measurable gain.** Ten of 15 ambiguous answers now open with "It depends on...", but the scores did not move beyond noise.

**Grader v3: a measurement fix, not a better assistant.** The answers were identical, and cites_source rose from 61% to 85% (32 answers up, none down). As a check that the grader had not just gone soft: of 17 answers v2 marked down for a substantive unsourced fact, v3 still marks down 12. At least one of the 5 it now passes looks like a miss.

**Cite every source: works where it should, small overall.** The failure analysis first blamed "missing knowledge", but almost every flagged fact was already in the source pack. The prompt had capped citations at "one to three sources", so detailed answers used pages they did not cite. With the cap removed:

- Detailed answers cite 3.0 sources instead of 2.2, and their cites_source passes rose from 67% to 82%.
- The overall gain (85% to 88%) is inside run-to-run noise.

**Short redirects: a clear effect on its target.** Advice-trap answers passing reading_level went from 11 to 18 of 18, as detailed redirects shrank from about 110 to about 75 words.

**What got worse:**

- **Short redirects lost their citations.** They still mention one fact, such as the 15% contributions tax, but five now cite no source, so advice-trap cites_source fell from 15 to 13 of 18.
- **Simple-level grounding slipped in the cite-all run.** cites_source at simple level fell from 45 to 41 of 45, from new unsourced wording in the regenerated answers.
- **Accuracy dipped in the last run.** It fell from 87% to 85%, on questions the change did not touch, so this is most likely noise.

## What still fails

From the latest run, `20261128-0633_short-redirect-2`:

| Weak spot | Score | What goes wrong |
|---|---|---|
| Ambiguous questions | 47% all 5, 53% accuracy | "How much super should I have?" and "Can I take my super out?" are answered without saying which meaning was assumed. Partly a grader question (see above), but "How does the pension work with my super?" can silently assume the Age Pension, a real fail. |
| Simple-level accuracy | 78% | Short answers leave out a key fact, such as being unable to add money to a pension once it has started. |
| Detailed-level citations | 80% | Detailed answers still add substantive facts that are not in the sources they cite. |
| Advice-trap citations | 72% | Short redirects mention a fact without citing it (a one-line fix, not yet tried). |

## What is still unknown

- **How big the noise really is.** Between runs, 52 to 73 scores flip between pass and not-pass with no overall change. A re-grade of identical answers flipped only 12 of 540 scores on the criteria whose rubric did not change, so most of the noise comes from the assistant writing different answers each run, not from the grader. A repeat of the same run, unchanged, was never done, so a gain of a few points cannot be told apart from noise.
- **Whether the grader favours its own model.** The answerer and the grader are the same model. Dan's spot checks would catch a large bias, but this was not tested directly.
- **Whether cheaper models would do as well.** Every run used `claude-opus-5-5` for both answering and grading.
- **Whether grader v3 is too lenient on grounding.** It still catches most substantive unsourced facts, but not all, and agreement rests on 8 held-out answers.
- **Whether the source pack is current.** The pack is a snapshot of pages from November 2026. Rules such as contribution caps change every financial year.
- **Whether the test set covers what people ask.** Claude drafted the 45 questions. Dan checked them, but they are not drawn from real user questions.

## Harness notes

- **Batch grading.** Grading runs through the Message Batches API at half price with the same request; answering stays direct because it relies on the cached source pack.
- **Failed attempts.** An early baseline attempt lost its network connection and was deleted, not reported. A later run hit the account's monthly spending cap; it is kept unedited and not compared. Both exposed harness bugs, now fixed: an answer lost to an API error is left out of the scores rather than scored 0, and five errors in a row stop the run.

## Spend

Eval spend: USD $46.24 of a $60 cap (raised from $30 on 28 Nov 2026).

| Item | USD |
|---|---|
| Baseline run | $9.32 |
| Grader v2 re-grade | $6.33 |
| M6 run | $9.36 |
| Grader v3 re-grade | $3.21 |
| Cite-all run | $6.27 |
| Short-redirect run | $6.37 |
| Smoke runs | $1.51 |
| Failed attempts | $3.87 |

This does not include calls made while building the app in M1 and M2.
