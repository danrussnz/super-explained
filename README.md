# Super Explained

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and an Anthropic API key.

```bash
git clone <this repo> super-explained
cd super-explained
uv sync
cp .env.example .env    # then edit .env and paste your key after ANTHROPIC_API_KEY=
uv run python scripts/ask.py --level standard
```

Ask your own question at any reading level (`simple`, `standard` or `detailed`):

```bash
uv run python scripts/ask.py "Can I choose my own super fund?" --level simple
```

Each call prints the answer, token usage and estimated cost (about USD $0.01 to $0.02).
