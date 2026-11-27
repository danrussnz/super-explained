# Super Explained

> Super is compulsory, understanding isn't.

Super Explained answers questions about Australian superannuation in plain English, at three reading levels (simple, standard and detailed). It answers only from a fixed pack of 26 ATO and Moneysmart pages, cites the pages it used, and politely redirects questions that ask for personal financial advice. It is built from scratch on the Claude API and comes with a published evaluation.

**Results:** [RESULTS.md](RESULTS.md) has the method, scores, grader agreement, what still fails and what is still unknown. [EVAL-LOG.md](EVAL-LOG.md) records every change in order, including the ones that made things worse.

> **General information only.** Super Explained gives general information, not financial advice. It does not take your personal situation, objectives or needs into account. Its sources are a snapshot of official pages from November 2026 and may be out of date. Before deciding anything about your own super, check with your super fund, the [ATO](https://www.ato.gov.au/) or [Moneysmart](https://moneysmart.gov.au/), or talk to a licensed financial adviser.

## Why I built it

Super is compulsory for most working Australians, but many people with low to moderate financial literacy do not understand their own. I first pitched this idea at a 2026 hackathon, and this is a public, from-scratch rebuild of it.

I also built it to show how I test an AI assistant, not just how I build one. The evaluation is the main part: a hand-checked test set with deliberate traps, a model grader checked against my own grades, one change per run, and a plain account of what failed.

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```bash
git clone https://github.com/danrussnz/super-explained.git
cd super-explained
uv sync
cp .env.example .env    # then edit .env and paste your key after ANTHROPIC_API_KEY=
uv run streamlit run app.py
```

Type a question, pick a reading level and press Explain. Each answer costs about USD $0.01 to $0.02 once the source pack is cached. The first call after a 5-minute gap costs about $0.22 to write the cache.

## Run the evals

```bash
uv run python evals/check_testset.py                       # check the test set (free)
uv run python evals/run_eval.py --label smoke --limit 1 --batch   # 1 case at 3 levels, well under $1
uv run python evals/run_eval.py --label my-run --batch     # all 45 cases, about USD $6 to $7
uv run python evals/regrade.py evals/runs/<run> --label my-regrade --batch   # new grader, same answers
uv run python evals/compare.py evals/runs/<runA> evals/runs/<runB>
uv run python evals/agreement.py evals/runs/<run>          # hand grades against the grader
```

Each run prints a cost estimate and asks before it spends anything. `--batch` sends the grading through the Message Batches API at half price. Each run writes a folder to `evals/runs/` with its config, answers, grades and summary. A spot-check sheet for hand grading goes to `evals/spot_checks/`.

## How it works

- `sources/` holds the source pack as plain text, listed in `sources/pack.yaml`. `scripts/fetch_sources.py` refreshes it from `sources/urls.txt`.
- `prompts/assistant_system.md` is the system prompt. The whole source pack goes into it and is cached.
- `superx/assistant.py` returns structured JSON: response type (answer, redirect or clarify), the answer, source ids and a general-information flag. Source ids are limited to known ids and turned into links by the app, so the model never writes a URL.
- `prompts/grader.md` is the grading rubric. Model ids, effort and prices are in `superx/config.py`.

## Licence

[MIT](LICENSE)
