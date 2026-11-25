"""Load the source pack from sources/pack.yaml and sources/text/."""

from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SOURCES_DIR = ROOT / "sources"


@lru_cache
def load_pack() -> dict[str, dict]:
    """Return {source_id: {id, title, url, publisher, page_updated, retrieved_date, text}}."""
    entries = yaml.safe_load((SOURCES_DIR / "pack.yaml").read_text())
    pack = {}
    for entry in entries:
        text = (SOURCES_DIR / "text" / f"{entry['id']}.md").read_text()
        pack[entry["id"]] = {**entry, "text": text}
    return pack


def sources_block() -> str:
    """Format every source for the system prompt. URLs are left out on purpose,
    so the model has no URL to copy and can only cite by id."""
    parts = []
    for source in load_pack().values():
        parts.append(
            f'<source id="{source["id"]}" title="{source["title"]}" '
            f'last_updated="{source["page_updated"]}">\n{source["text"].strip()}\n</source>'
        )
    return "\n\n".join(parts)
