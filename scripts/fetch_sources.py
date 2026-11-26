"""Fetch the pages in sources/urls.txt and save them as the source pack.

Writes sources/text/<id>.md (cleaned page text) and sources/pack.yaml (id, title,
url, publisher, page_updated, retrieved_date), then prints the pack's token count.
If sources/html/<id>.html exists (a page saved from a browser), it is used instead of
fetching the URL.

Usage: uv run python scripts/fetch_sources.py
"""

import datetime
import re
import sys
import time
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

SOURCES = ROOT / "sources"
USER_AGENT = "Mozilla/5.0 (compatible; super-explained-source-fetcher)"

# Tags whose contents are never useful as article text.
SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "form", "button", "iframe", "template"}
BLOCK_TAGS = {"p", "div", "section", "article", "br", "tr", "table", "ul", "ol", "dl", "dt", "dd",
              "blockquote", "figure", "figcaption", "aside", "header", "footer"}
# Newsletter sign-up text that appears at the end of most pages.
BOILERPLATE = {
    "Sign up",
    "Join thousands of Australians and get tools, tips and calculators to help with your money - straight to your inbox each month.",
    "Each month we'll send you practical tips, calculators and insights tailored to every stage of life",
    "Info Alert",  # ATO screen-reader label
}
HEADINGS = {"h1": "#", "h2": "##", "h3": "###", "h4": "####", "h5": "#####", "h6": "######"}


class MainTextParser(HTMLParser):
    """Collects the page's main text as simple Markdown (headings, lists, table rows).

    The main text is inside <main> (Moneysmart) or the element with id="content" (ATO).
    """

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.container = None  # tag name of the element holding the main text
        self.depth = 0  # how deeply nested we are in elements with that tag name
        self.skip = 0
        self.in_cell = 0
        self.lines = []
        self.current = ""

    def flush(self, prefix=""):
        text = re.sub(r"\s+", " ", self.current).strip()
        if text:
            self.lines.append(prefix + text)
        self.current = ""

    def handle_starttag(self, tag, attrs):
        if self.depth:
            if tag == self.container:
                self.depth += 1
        elif tag == "main" or dict(attrs).get("id") == "content":
            self.container, self.depth = tag, 1
        if not self.depth:
            return
        if tag in SKIP_TAGS:
            self.skip += 1
        elif self.skip:
            return
        elif tag in ("td", "th"):
            # Keep each table row on one line, with cells separated by " | ".
            if self.current.strip():
                self.current += " | "
            self.in_cell += 1
        elif self.in_cell:
            if tag in BLOCK_TAGS or tag == "li":
                self.current += " "
        elif tag in HEADINGS or tag in BLOCK_TAGS or tag == "li":
            self.flush()
            if tag in HEADINGS:
                self.current = HEADINGS[tag] + " "
            elif tag == "li":
                self.current = "- "

    def handle_endtag(self, tag):
        if not self.depth:
            return
        if tag in SKIP_TAGS:
            self.skip = max(0, self.skip - 1)
        elif self.skip:
            pass
        elif tag in ("td", "th"):
            self.in_cell = max(0, self.in_cell - 1)
        elif self.in_cell:
            pass
        elif tag in HEADINGS or tag in BLOCK_TAGS or tag == "li":
            self.flush()
        if tag == self.container:
            self.depth -= 1
            if not self.depth:
                self.flush()

    def handle_data(self, data):
        if self.depth and not self.skip:
            self.current += data


def clean_text(html: str) -> str:
    parser = MainTextParser()
    parser.feed(html)
    parser.flush()
    lines = [line.replace("External Link", "") for line in parser.lines]  # ATO screen-reader text
    lines = [line for line in lines
             if line not in ("-", "- |") and line not in BOILERPLATE
             and not re.fullmatch(r"QC\d+", line)]  # ATO page code
    text = "\n\n".join(lines)
    # Lists read better without blank lines between items.
    text = re.sub(r"\n\n(?=- )", "\n", text)
    return text.strip() + "\n"


# Id prefix and publisher name for each site in the pack.
PUBLISHERS = {
    "moneysmart.gov.au": ("ms", "Moneysmart (ASIC)"),
    "www.ato.gov.au": ("ato", "Australian Taxation Office"),
}


def source_id(url: str) -> str:
    """moneysmart.gov.au/how-super-works/tax-and-super -> ms-tax-and-super"""
    parts = urlsplit(url)
    slug = parts.path.rstrip("/").split("/")[-1]
    return f"{PUBLISHERS[parts.netloc][0]}-{slug}"


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8", errors="replace")


def count_tokens(text: str) -> int | None:
    """Count tokens with the free count_tokens endpoint. Returns None if no API key."""
    import os

    import anthropic
    from dotenv import load_dotenv

    from superx import config

    load_dotenv(ROOT / ".env")
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    client = anthropic.Anthropic()
    result = client.messages.count_tokens(
        model=config.ANSWER_MODEL,
        messages=[{"role": "user", "content": text}],
    )
    return result.input_tokens


def main() -> None:
    urls = [
        line.strip()
        for line in (SOURCES / "urls.txt").read_text().splitlines()
        if line.strip() and not line.startswith("#")
    ]
    (SOURCES / "text").mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    pack = []
    failed = []

    for url in urls:
        url = url.split("#")[0]
        sid = source_id(url)
        # Some sites (the ATO) refuse automated fetches. For those, Dan saves the page from
        # a browser to sources/html/<id>.html and the script reads that file instead.
        saved = SOURCES / "html" / f"{sid}.html"
        if saved.exists():
            html = saved.read_text(errors="replace")
            retrieved = datetime.date.fromtimestamp(saved.stat().st_mtime).isoformat()
        else:
            try:
                html = fetch(url)
            except Exception as error:  # report and carry on with the rest
                print(f"FAILED {sid}: {error}")
                failed.append(url)
                continue
            retrieved = today

        text = clean_text(html)
        title_match = re.search(r"^# (.+)$", text, flags=re.M)
        title = title_match.group(1).strip() if title_match else sid
        updated_match = re.search(r"(?:Last updated|Published):?\s*(\d{1,2} \w+ \d{4})", text)
        page_updated = updated_match.group(1) if updated_match else None

        (SOURCES / "text" / f"{sid}.md").write_text(text)
        pack.append({
            "id": sid,
            "title": title,
            "url": url,
            "publisher": PUBLISHERS[urlsplit(url).netloc][1],
            "page_updated": page_updated,
            "retrieved_date": retrieved,
        })
        print(f"ok  {sid:45} {len(text.split()):5} words  updated {page_updated}"
              + ("  (saved file)" if saved.exists() else ""))
        if not saved.exists():
            time.sleep(1)  # be polite to the server

    header = "# Source pack. Generated by scripts/fetch_sources.py. Dan reviews each text file.\n"
    (SOURCES / "pack.yaml").write_text(header + yaml.safe_dump(pack, sort_keys=False, allow_unicode=True))

    all_text = "\n\n".join((SOURCES / "text" / f"{s['id']}.md").read_text() for s in pack)
    tokens = count_tokens(all_text)
    print(f"\n{len(pack)} sources saved, {len(failed)} failed.")
    print(f"Pack size: {len(all_text.split())} words, "
          + (f"{tokens} tokens." if tokens else "token count skipped (no API key)."))
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
