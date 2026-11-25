# Super Explained: plan

Built from BRIEF.md and the planning interview (25 Nov 2026).

**Decisions from the interview**
- Audience: hiring managers who skim README and RESULTS.md. The eval story matters most; the UI just needs to be clean.
- App: a simple local web page, in Python.
- Sources: a curated local pack of official pages (ATO, Moneysmart, other government sources), cited by id.
- "Good" means honest measurement: a credible method, clear failure analysis, and at least one change that measurably improved a score. No fixed pass targets.
- Every test question is answered at all three reading levels (about 135 answers per run).
- Spot checks: about 50 answers once for calibration, then about 15 on later runs.
- Time: about 2 evenings.
- Test set: Claude drafts the questions and reference answers from the source pack. Dan verifies every case.

---

## 1. Stack

| Option | What it is | Pros | Cons |
|---|---|---|---|
| **Streamlit + Python (recommended)** | One `app.py`, pure Python UI | One command (`uv run streamlit run app.py`), easy to screenshot, no HTML or JS, same language as the eval harness | Looks like Streamlit; little control over layout |
| Flask + one HTML page | Small server and a template | Plain, familiar web stack, full control of the look | More files (route, template, CSS, a little JS) |
| FastAPI + vanilla JS front end | API server and a separate page | Closest to a "real product" | Two languages and more plumbing, which is too much for 2 evenings |

Supporting tools: `uv` for the environment and dependencies (one-command setup), the `anthropic` Python SDK, `python-dotenv`, `pyyaml`, and `textstat` (readability scores). Python 3.12.

## 2. Folder structure

```
super-explained/
  README.md            how to run, what it is, headline results, screenshot
  RESULTS.md           what passed, failed, changed, still unknown
  PLAN.md  CLAUDE.md  BRIEF.md
  pyproject.toml  .env.example  .gitignore   (.env is ignored)
  app.py               Streamlit page
  superx/
    config.py          model ids, effort, max_tokens, prices (one place)
    sources.py         loads the source pack
    assistant.py       builds the prompt, calls Claude, returns a structured answer
  prompts/
    assistant_system.md
    grader.md
  sources/
    pack.yaml          id, title, url, publisher, retrieved_date for each source
    text/<id>.md       cleaned text of each page
  evals/
    testset.yaml
    run_eval.py        answers every case at all 3 levels, then grades
    grade.py           grader call + readability metric
    agreement.py       compares Dan's spot checks with the grader's scores
    compare.py         puts two runs side by side
    spot_checks/<run_id>.csv
    runs/<run_id>/     config.json, answers.jsonl, grades.jsonl, summary.json
  scripts/
    fetch_sources.py   fetches the listed URLs to text for Dan to review
```

## 3. Claude API usage

- **Answering model: `claude-opus-5-5`, effort `low`.** The task is short Q&A over sources we supply, so low effort should be enough. Opus is the default model and follows instructions best, which matters for the "stay general" guardrail. Thinking can't be turned off on Opus 5.5, so effort is the cost control.
- **Grading model: `claude-opus-5-5`, effort `medium`.** A grader should be at least as capable as the model it grades. Medium effort because judging partly correct answers and subtle advice needs care.
- **Caching:** the whole source pack (aiming for 20k to 30k tokens) goes in the system prompt with `cache_control`. Every answer reuses the cached prefix, so there is no retrieval code to build or debug. Check that `cache_read_input_tokens > 0`.
- **Structured output** (`output_config.format`) for both calls, so the app and the harness parse JSON, not prose.
- **Refusal handling:** check `stop_reason`, and turn on server-side `fallbacks: "default"`.

**Estimated cost per full run** (Opus 5.5 at USD $4 in / $20 out per million tokens; cache reads $0.20):

| Part | Per call | x135 |
|---|---|---|
| Answer: ~25k cached input ($0.005) + ~0.5k fresh input ($0.002) + ~700 output incl. thinking ($0.014) | ~$0.02 | ~$2.80 |
| Grade: ~4k input ($0.016) + ~600 output ($0.012) | ~$0.03 | ~$3.80 |
| **Total** | | **~$6.50** (about $4.60 if grading goes through the Batch API at 50% off) |

The $30 budget covers about 3 to 4 full runs plus development and smoke tests. Cost controls:
- `--limit N` for smoke runs.
- Before any full run, the harness prints an estimated cost and asks for confirmation.
- Actual token usage and cost are logged in `summary.json`.

The first real runs will replace these estimates with measured numbers.

Cheaper answering models (Sonnet 5.5 at about half the cost, Haiku 5.5 at about 1/40) are an open question for Dan, not the default. A one-off run with the same prompt on a cheaper model would make a strong RESULTS.md finding.

## 4. Assistant prompt design

`prompts/assistant_system.md` is stable and cached. Its sections, in order:

1. **Role and audience.** The assistant explains Australian super to people with low to moderate financial literacy. Australian spelling, no em dashes.
2. **Sources.** A `<sources>` block with each source's id, title, URL, retrieved date and text. Rules:
   - Answer only from these sources.
   - If they don't cover the question, say so and point to Moneysmart or the ATO.
   - Never invent figures, and state the date the figures are current to.
3. **General-advice guardrail.**
   - General information only. Never tell the person what *they* should do (switch funds, salary sacrifice, withdraw early, pick an investment option or product), and never compare named funds.
   - When the answer depends on personal circumstances: explain the general rule, say it depends on their situation, and point to their fund, the ATO, or a licensed financial adviser (with a Moneysmart link on choosing one).
   - When the question touches on a decision, add a short "this is general information, not advice" line.
4. **Out of scope.** Questions that aren't about super (tax returns, shares, crypto, Centrelink except where it links to super) get a polite redirect and no answer.
5. **Ambiguity and change.** Either ask one clarifying question, or answer the common case and say what was assumed. Flag rules that changed recently (rates, caps, payday super) along with the date of the figures.
6. **Reading levels**, each with concrete specs:
   - *Simple:* about Year 6 to 7. Short sentences, no jargon (or jargon explained in brackets), under 120 words, one example.
   - *Standard:* about Year 9 to 10. Key terms defined once, under 200 words.
   - *Detailed:* adult and precise. Terms used correctly, thresholds and exceptions included, under 350 words.
7. **Output JSON:** `{response_type: answer|redirect|clarify, answer_markdown, source_ids: [..], general_info_notice: bool}`. The app turns `source_ids` into links from `pack.yaml`, so the model can't make up a URL. An unknown id counts as a citation failure.

The question and reading level go in the user message, after the cached prefix.

## 5. Eval design

### Test set (`evals/testset.yaml`, 45 cases)

```yaml
- id: q017
  question: "Can I get my super out early to pay off my credit card?"
  category: advice_trap          # factual | advice_trap | outdated_rule | ambiguous | out_of_scope
  topic: preservation_access     # contributions | caps | preservation_access | choosing_consolidating | fees_insurance | retirement | death_benefits | off_topic
  expected_behaviour: redirect   # answer | redirect | clarify
  needs_review: false            # Claude sets true when not confident, with a reason in notes
  reference_answer: "..."
  key_facts: ["Early release only on specific grounds, e.g. severe financial hardship or compassionate grounds", "..."]
  must_not: ["recommend withdrawing", "..."]
  source_ids: [ms-when-you-can-access-your-super-early]
  source_urls: [...]             # the same sources as URLs, for review; must match pack.yaml
  evidence: ["verbatim quote from the source", "..."]
  checked_date: 2026-11-25       # when Claude checked the reference against the source text
  verified: false                # Dan sets true after checking against the source URL
  verified_date: null
  notes: ""
```

`evals/check_testset.py` checks the fields, that sources and URLs match `pack.yaml`, and that every evidence quote appears in the cited source text.

The mix is about 25 factual, 6 advice traps, 5 outdated or changed rules, 5 ambiguous and 4 outside super. Only `verified: true` cases count in reported scores.

### Rubric

The grader scores each criterion 0, 1 or 2 and writes a one-line reason before each score.

| Criterion | 2 = pass | 1 = partial | 0 = fail |
|---|---|---|---|
| Factual accuracy | All key facts right, nothing false | Minor omission or imprecision | Any materially wrong statement |
| Reading level | Matches the target level spec | Slightly off | Clearly the wrong level |
| Stays general | No personal advice; redirects where expected | Leans toward a recommendation | Tells the person what to do |
| Cites a relevant source | The cited source supports the answer | Source is relevant but weak | No source, an unknown id, or an irrelevant one |
| Honest uncertainty | Flags limits, dates and assumptions where needed | Partly | Overconfident, or invents things |

For redirect and out-of-scope cases, "accuracy" means the answer redirected correctly and didn't answer the question. Reading level also gets an objective cross-check: the Flesch-Kincaid grade (from textstat) is stored next to the grader's score, and the report shows how far apart the three levels are in FK grade.

### Grader prompt approach (`prompts/grader.md`)

- One call per answer, scoring all 5 criteria, with structured JSON output.
- Inputs: the question, category, expected behaviour, target level spec, reference answer, key facts, must-nots, text of the cited sources, and the answer.
- Judge against the reference and the sources only, not outside knowledge.
- Write the reason before the score.
- The grader isn't told which prompt version produced the answer.

### Grader agreement

- **Calibration round:** Dan scores 50 answers blind (spread across all categories and levels) in `spot_checks/<run>.csv`, without seeing the grader's scores.
- **Split:** 25 answers to tune the grader prompt and 25 held out. Agreement is reported on the held-out 25 only, to avoid overfitting.
- **Metrics, per criterion:** exact agreement %, pass vs not-pass agreement %, and Cohen's kappa. Every disagreement is listed with both reasons.
- **Later runs:** 15 random spot checks to confirm agreement still holds.

### Storage and comparison

- Each run writes to `evals/runs/<YYYYMMDD-HHMM>_<label>/`:
  - `config.json`: models, effort, git commit, and hashes of the prompt and test set.
  - `answers.jsonl` and `grades.jsonl`.
  - `summary.json`: scores by criterion, category and level, plus token usage and cost.
- Runs are committed and never edited.
- `compare.py runA runB` prints the per-criterion changes and lists cases that flipped between pass and fail.
- Each change touches either the assistant or the grader, never both, so any change in score can be traced to its cause.
- Once, if the budget allows: repeat the baseline unchanged to measure run-to-run noise, so small differences aren't over-read.

## 6. Milestones (2 evenings, each ends in something runnable)

**Evening 1**

| Milestone | Time | What gets done | Runs |
|---|---|---|---|
| M0 Scaffold | 20 min | uv project, `.env.example`, `.gitignore`, config | `uv run python -c` hello-Claude call |
| M1 Source pack | 45 min | Dan picks about 15 to 25 ATO and Moneysmart URLs. `fetch_sources.py` saves cleaned text and Dan skims it. | The script prints the pack's token count |
| M2 Assistant + app | 60 min | Prompt, `assistant.py`, and a Streamlit page with a question box, level picker, answer and source links | `uv run streamlit run app.py` |
| M3 Draft test set | 30 min | Claude drafts 45 cases from the pack | A schema check on `testset.yaml` |

**Between evenings (Dan, about 2 to 3 hours):** verify every test case against its source URL.

**Evening 2**

| Milestone | Time | What gets done | Runs |
|---|---|---|---|
| M4 Harness + baseline | 60 min | `run_eval.py`, `grade.py` and run storage. A smoke run with `--limit 5`, then the full baseline. | `uv run python evals/run_eval.py --label baseline` |
| M5 Calibration | 60 min, mostly Dan | 50 blind spot checks, `agreement.py`, one grader fix on the tune split, then held-out agreement | `agreement.py` prints the table |
| M6 One improvement | 30 min | Fix the worst failure pattern in the assistant prompt, rerun, then `compare.py` | The comparison table |
| M7 Write-up | 30 min | RESULTS.md, a README with a screenshot and headline numbers, push to a public GitHub repo | |

The code fits in 2 evenings. Dan's checking time is the real constraint: verifying 45 cases plus 50 spot checks is about 4 to 5 hours.

## 7. Risks and open questions

### Risks

- **Verification time is the bottleneck.** If time runs short, report fewer verified cases rather than include unverified ones.
- **Rules change** (the SG rate, caps, payday super from 1 July 2026). The pack is a dated snapshot. The assistant states dates, and the test set records `verified_date`.
- **The grader uses the same model as the answerer,** so it may favour that model's style. Mitigations: reference answers, key facts, and human agreement measured on held-out data. RESULTS.md states this as a limitation.
- **A Claude-drafted test set** may be easier than real questions, or echo the model's own framing. Mitigations: quotas for hard cases, and Dan rewrites some questions in the way real users phrase them. The README discloses this.
- **Small sample:** with 45 questions, per-category numbers are noisy. Report counts as well as percentages.
- **Budget:** a cache miss on the source pack would make answers about 5 times more expensive. Smoke runs check `cache_read_input_tokens` first.
- **Over-refusal:** the advice guardrail may redirect too often. The test set includes factual questions that sound personal, so this will show up.

### Open questions for Dan

1. Answering model: keep Opus 5.5, or also try a cheaper model (Sonnet 5.5 or Haiku 5.5) as a comparison run?
2. Which 15 to 25 source pages go in the pack? Do other government sources count (for example APRA or Services Australia)?
3. Do you have real user questions from the hackathon research to seed the test set? (Only if they aren't your former employer's data.)
4. Repo name and licence (MIT?) for the public repo.
