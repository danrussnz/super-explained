# Super Explained

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```bash
git clone <this repo> super-explained
cd super-explained
uv sync
cp .env.example .env    # then edit .env and paste your key after ANTHROPIC_API_KEY=
uv run streamlit run app.py
```

Type a question, pick a reading level (`simple`, `standard` or `detailed`) and press Explain. Each answer costs about USD $0.01 to $0.02 once the source pack is cached (the first call after a 5-minute gap costs about $0.22 to write the cache).

## How it works

- `sources/` holds 26 ATO and Moneysmart pages as plain text, listed in `sources/pack.yaml`. Refresh them with `uv run python scripts/fetch_sources.py` (URLs in `sources/urls.txt`).
- `prompts/assistant_system.md` is the system prompt. The whole source pack goes into it and is cached.
- `superx/assistant.py` returns structured JSON: response type (answer, redirect or clarify), the answer, source ids and a general-information flag. Source ids are limited to known ids and turned into links by the app, so the model never writes a URL.
- `uv run python scripts/try_samples.py` runs five sample questions covering the advice guardrail and the reading levels.
