# Super Explained

A plain-English explainer for Australian superannuation, built from scratch on the Claude API, with a published evaluation. It is portfolio evidence for Applied AI roles, and the eval is the most important part. BRIEF.md (goals and scope) and PLAN.md (design and milestones) are the source of truth. Read both before starting work.

## Writing
- Australian spelling everywhere.
- No em dashes anywhere: code comments, docs, prompts, or instructions for model output.

## Working style
- Ask Dan clarifying questions one at a time.
- Propose the simplest option that works and show the trade-offs in a short table.
- Commit after each completed milestone with a clear message.

## Constraints
- Written from scratch. No code, content, branding or data from Dan's former employer.
- The API key lives only in `.env`, which is gitignored. Never commit or print it.
- Budget cap is USD $60 total (raised from $30 on 28 Nov 2026). Before any full eval run, show the estimated cost and get Dan's OK. Use `--limit N` for smoke tests.
- Plain, readable code over production engineering. Keep the README short.

## Stack
- Python 3.12, uv, Streamlit, the `anthropic` SDK, python-dotenv, pyyaml, textstat.
- Ask before adding any other framework or dependency.

## Models and prompts
- Model ids, effort, max_tokens and prices live only in `superx/config.py`. Answerer and grader are both `claude-opus-5-5`.
- Prompts live as files in `prompts/`, not as inline strings.

## Sources
- The assistant answers only from the source pack in `sources/`.
- Citations are source ids, resolved to URLs through `sources/pack.yaml`. The model never writes URLs itself.

## Eval rules
- Only `verified: true` test cases count in reported scores. Claude may draft cases but never sets `verified`. Only Dan does.
- Folders in `evals/runs/` are never edited after a run writes them.
- In any one run, change either the assistant or the grader, never both.
- Report grader agreement on the held-out spot checks only.
- RESULTS.md states failures and unknowns plainly.

## Commands
- `uv sync`
- `uv run streamlit run app.py`
- `uv run python evals/check_testset.py`
- `uv run python evals/run_eval.py --label <name> [--limit N] [--batch]`
- `uv run python evals/regrade.py <run> --label <name> [--limit N] [--batch]`
- `uv run python evals/compare.py <runA> <runB>`
- `uv run python evals/agreement.py <run>`
