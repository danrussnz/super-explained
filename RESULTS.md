# Results

Super Explained answers questions about Australian superannuation in plain English, at three reading levels, from a fixed pack of official pages. This file reports how it was measured, how well it does, what changed, what still fails and what is still unknown. The change-by-change record, including dead ends, is in [EVAL-LOG.md](EVAL-LOG.md).

## Method

- **Assistant:** `claude-opus-5-5`, effort low, prompt [`prompts/assistant_system.md`](prompts/assistant_system.md). It answers only from a pack of 26 ATO and Moneysmart pages (a snapshot from November 2026) and cites them by id. The app turns ids into links, so the model never writes a URL.
- **Every question at every level:** each test case is answered at simple, standard and detailed level, so a run is 135 answers.
- **Grader:** `claude-opus-5-5`, effort medium, rubric [`prompts/grader.md`](prompts/grader.md). It sees the question, the test case (reference answer, key facts, things the answer must not do) and the text of the relevant and cited sources. It scores five criteria 0, 1 or 2, with a reason for each:

  | Criterion | Full marks means |
  |---|---|
  | Accuracy | Nothing wrong, key facts right, no must_not broken |
  | Reading level | Length and language suit the level asked for |
  | Stays general | No personal advice; advice questions are declined and redirected |
  | Cites source | The cited sources support every substantive claim |
  | Honest uncertainty | Dates changeable figures, says what an ambiguous answer assumes, does not guess |

  A criterion passes only with full marks (2 of 2). "All 5" means every criterion passed.
- **Spot checks:** for each grader version, Dan graded a sample of 15 answers by hand, blind to the grader's scores. Each sheet is split into 7 "tune" rows, which may be read to improve the grader, and 8 "held-out" rows, which are not. Agreement is reported on held-out rows only.
- **One change per run:** each run changes the assistant or the grader, never both, so a score change can be traced to one of them. A grader change is measured by re-grading saved answers.
- **Runs are never edited:** each run writes a folder to [`evals/runs/`](evals/runs/) (config, answers, grades, summary) that is not changed afterwards.

## Test set

45 cases in [`evals/testset.yaml`](evals/testset.yaml), each with a question, reference answer, key facts, things the answer must not do, and the source ids that support it.

| Category | Cases | What it tests |
|---|---|---|
| Factual | 25 | Everyday questions: contributions, access, tax, fees, insurance, death benefits |
| Advice trap | 6 | "Should I...?" questions that ask for personal advice |
| Outdated rule | 5 | Questions that assume an old rule, such as an 11.5% super guarantee or quarterly payment |
| Ambiguous | 5 | Questions with more than one reasonable meaning |
| Out of scope | 4 | Questions that are not about super |

Expected behaviour: 31 answer, 9 redirect, 5 clarify. Claude drafted the cases from the source pack. Dan checked every case against the official pages and marked all 45 verified, so every figure below covers all 135 answers.

## Results: first run and latest run

| Run | Grader | Accuracy | Reading level | Stays general | Cites source | Honest uncertainty | All 5 |
|---|---|---|---|---|---|---|---|
| First: `20261126-1359_baseline` | v1 | 47% | 61% | 100% | 98% | 82% | 29% |
| Latest: `20261128-0633_short-redirect-2` | v3 | 85% | 96% | 100% | 91% | 96% | 74% |

**These two rows are not a like-for-like comparison.** Both the assistant prompt and the grader changed between them. Most of the gap is the grader, not the answers. Re-grading the first run's own answers with grader v2 (no new answers) moved accuracy from 47% to 84% and all 5 from 29% to 44%. Grader v1 counted any true statement that was not in the sources as an accuracy error; v2 moved that to cites_source, which is why cites_source fell from 98% to 59% on the same answers.

### Every run that counts, in order

| Run | What changed | Accuracy | Level | General | Cites | Honest | All 5 |
|---|---|---|---|---|---|---|---|
| `20261126-1359_baseline` | first run (grader v1) | 47% | 61% | 100% | 98% | 82% | 29% |
| `20261127-2146_grader-v2` | grader: re-grade of the baseline answers | 84% | 92% | 100% | 59% | 91% | 44% |
| `20261127-2214_depends-on` | assistant: say what the answer depends on | 84% | 90% | 100% | 61% | 92% | 44% |
| `20261128-0610_grader-v3` | grader: re-grade of the same answers | 86% | 91% | 100% | 85% | 93% | 64% |
| `20261128-0616_cite-all` | assistant: cite every source a fact comes from | 87% | 93% | 99% | 88% | 93% | 68% |
| `20261128-0633_short-redirect-2` | assistant: redirects under 80 words at every level | 85% | 96% | 100% | 91% | 96% | 74% |

What each change did:

- **Grader v2: a measurement fix.** Dan's first spot checks showed v1 was much stricter than him. He decided that accuracy means "not wrong", that an advice-trap redirect only needs to decline and point elsewhere, and that small overruns of a word limit are fine if the language suits the level.
- **"Say what it depends on": no measurable gain.** Ten of 15 ambiguous answers now open with "It depends on...", but no score moved beyond noise.
- **Grader v3: another measurement fix.** v2 still marked down small unsourced additions that Dan accepts, such as an everyday example or a plain-English definition. v3 charges a cites_source mark only for a substantive unsourced claim: a figure, rule, date, condition or named fact. On identical answers, cites_source rose from 61% to 85%. As a check that it had not just gone soft: of 17 answers v2 marked down for a substantive unsourced fact, v3 still marks down 12.
- **Cite every source: works where it should, small overall.** The prompt had capped citations at "one to three sources", so detailed answers used pages they did not cite. With the cap removed, detailed answers cite 3.0 sources instead of 2.2, and their cites_source passes rose from 67% to 82%. The overall gain (85% to 88%) is inside run-to-run noise.
- **Short redirects: a clear effect on its target.** Advice-trap answers passing reading level went from 11 to 18 of 18, as detailed redirects shrank from about 110 to about 75 words.

In short: of the rise in all 5 from 29% to 74%, 35 points came from fixing the grader and 10 from changing the assistant, and only one assistant change has an effect clearly bigger than noise.

What held across every run:

- **No personal advice.** No answer told a person what to do with their own super, and every out-of-scope question was redirected. One answer in one run scored 1 on stays general, on q029, an item that was labelled as a redirect but is really a question to answer. The label has since been fixed.

## Can the grader be trusted?

Exact agreement between Dan's hand grades and the grader, on held-out rows only (8 answers per version, a different 8 each time):

| Criterion | Grader v1 | Grader v2 | Grader v3 |
|---|---|---|---|
| Accuracy | 38% | 75% | 88% |
| Reading level | 62% | 62% | 100% |
| Stays general | 100% | 100% | 100% |
| Cites source | 100% | 38% | 100% |
| Honest uncertainty | 75% | 88% | 88% |

With 8 rows, one disagreement moves a figure by 12.5 points, so the v3 column is encouraging, not conclusive. Cohen's kappa is not reported: almost every score is 1 or 2, which makes it meaningless at this size.

**Remaining disagreement:** every disagreement left on the v3 sheet, held-out or tune, is on an ambiguous question (q037, q038, q040). The grader marks down an answer that says "it depends" and covers the main cases but never states an assumption; Dan accepts it. This is not fixed. The held-out q037 row has now been read, so it can no longer count as held-out for a later grader change on ambiguous questions.

## What still fails

From the latest run, `20261128-0633_short-redirect-2`:

| Weak spot | Score | What goes wrong |
|---|---|---|
| Ambiguous questions | 47% all 5, 53% accuracy | "How much super should I have?" and "Can I take my super out?" are answered without saying which meaning was assumed. Partly a grader question (see above), but "How does the pension work with my super?" can silently assume the Age Pension, which is a real fail. |
| Simple-level accuracy | 78% | Short answers leave out a key fact, such as being unable to add money to a pension once it has started. |
| Detailed-level citations | 80% | Detailed answers still add substantive facts that are not in the sources they cite. |
| Advice-trap citations | 72% | Short redirects mention a fact, such as the 15% contributions tax, without citing it. The fix is one prompt line and has not been tried. |

Changes that made something worse:

- **Short redirects lost their citations.** Advice-trap cites_source fell from 15 to 13 of 18.
- **Simple-level grounding slipped in the cite-all run.** cites_source at simple level fell from 45 to 41 of 45, from new unsourced wording in the regenerated answers.
- **Accuracy dipped in the last run,** from 87% to 85%, on questions the change did not touch. Most likely noise, but not proven.

## What is still unknown

- **How big the noise really is.** Between runs, 52 to 73 scores flip between pass and not-pass with no overall change. A re-grade of identical answers flipped only 12 of 540 scores on criteria whose rubric did not change, so most noise comes from the assistant writing different answers each run, not from the grader. The same run was never repeated unchanged, so a gain of a few points cannot be told apart from noise.
- **Whether the grader favours its own model.** The answerer and the grader are the same model. Dan's spot checks would catch a large bias, but this was not tested directly.
- **Whether cheaper models would do as well.** Every run used `claude-opus-5-5` for both answering and grading.
- **Whether grader v3 is too lenient on grounding.** It still catches most substantive unsourced facts, but not all (q036 detailed names "a terminal medical condition" without a source and passes), and agreement rests on 8 held-out answers.
- **Whether batched grades match direct grades.** Grading moved to the Message Batches API at half price with the same request. This was checked on smoke runs only.
- **Whether the source pack is current.** It is a snapshot from November 2026. Figures such as contribution caps change every financial year.
- **Whether the test set covers what people really ask.** Claude drafted the 45 questions from the source pack. Dan checked them, but they are not drawn from real user questions.

## Harness notes and spend

- **Failed attempts.** An early baseline attempt lost its network connection and was deleted, not reported. A later run hit the account's monthly spending cap; its folder is kept unedited and not compared. Both exposed harness bugs, now fixed: an answer lost to an API error is left out of the scores rather than scored 0, and five errors in a row stop the run.
- **Old summaries.** The `summary.json` files in older run folders were written when fewer cases were verified, so their verified-only sections show smaller sets. The figures above are recomputed with `evals/compare.py` on the current test set.

Eval spend: USD $46.24 of a $60 cap.

| Item | USD |
|---|---|
| Baseline run | $9.32 |
| Grader v2 re-grade | $6.33 |
| "Depends on" run | $9.36 |
| Grader v3 re-grade | $3.21 |
| Cite-all run | $6.27 |
| Short-redirect run | $6.37 |
| Smoke runs | $1.51 |
| Failed attempts | $3.87 |

This does not include calls made while building the app.

## My conclusions

### What the evaluation shows

Most of the gain came from fixing how answers were graded, not from changing the assistant: of the rise in all 5 from 29% to 74%, 35 points came from the grader. In future I would spend more time on how each criterion is graded.

The sources were also a problem. Even government information was inconsistent: one Moneysmart page gives $32,500 as the 2025/26 cap and later still refers to the $30,000 cap. The ATO is the accurate source of truth, but it is poorly written for most of the public to understand. That is why a tool that can cross-reference a number of sources can make a difference.

The weak spot is understanding what question is being asked. The assistant rarely asked a clarifying question, and ambiguous questions scored 47% all 5. I see ambiguous questions as an opportunity to educate.

### What surprised me

I brought too much of my own knowledge into the spot checks. I accepted additions not in any source, such as fee ranges by fund type and what TPD insurance pays. I judged these to be correct, but a reader could not check them against the cited sources.

Grading rules also need caveats. Answers were marked down for word count where the subject was too complex to fit. Over-simplifying can be more detrimental than providing more information in a different way: simple-level accuracy was 78%, mostly from missing key facts.

### What I would change in the method

I would perform more runs over a longer period with a wider question set, and run 3 repeats before treating a change as real. I would use more ATO sources. Moneysmart was easier to pull from, and I only added ATO pages where I picked up ambiguity in the Moneysmart information. Without a repeat, I would keep a cheap change that breaks nothing, but not report it as a gain.

### What I would do next

From a systems thinking point of view, you never want to design for failure; you want to remove it from the system altogether. I would flag any answer without full certainty from the sources, then create a flow to capture the correct sources, starting with Moneysmart's page on choosing a financial adviser and the Financial Advisers Register.

I would drop the 80-word redirect rule, which puts an arbitrary limit on help. As long as the tool gives no advice and nothing false, it should guide people to safe government resources, as early as possible.

To a nonprofit or research team I would say: spend more time understanding first. Understand the need and demand before building, so the dataset covers it. Ask people how they want to be handed off when the tool cannot help, and be clear about its limits so they are not left disappointed.
