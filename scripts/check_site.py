"""Check the built website: every internal link points to a file that exists, every page has one <h1>,
a title and a description, and all structured data is valid JSON. Run after build.py:

    python scripts/check_site.py

Exits with an error listing the problems, so the GitHub workflow stops before publishing a broken site.
"""
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

DOCS = Path(__file__).resolve().parent.parent / "docs"


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.ids, self.h1, self.title, self.desc, self.ld = [], set(), 0, "", "", []
        self._in, self._buf = None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") in ("stylesheet", "icon"):
            self.links.append(a["href"])
        if tag == "script" and a.get("src"):
            self.links.append(a["src"])
        if tag == "h1":
            self.h1 += 1
        if tag == "meta" and a.get("name") == "description":
            self.desc = a.get("content", "")
        if tag in ("title",) or (tag == "script" and a.get("type") == "application/ld+json"):
            self._in, self._buf = tag, []

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._in == tag:
            text = "".join(self._buf)
            if tag == "title":
                self.title = text.strip()
            else:
                self.ld.append(text)
            self._in = None


def main():
    problems = []
    pages = sorted(DOCS.rglob("*.html"))
    parsed = {}
    for path in pages:
        p = Page()
        p.feed(path.read_text(encoding="utf-8"))
        parsed[path] = p
    for path, p in parsed.items():
        rel = path.relative_to(DOCS)
        if p.h1 != 1:
            problems.append(f"{rel}: {p.h1} <h1> elements (expected 1)")
        if not p.title:
            problems.append(f"{rel}: no <title>")
        if not 50 <= len(p.desc) <= 320:
            problems.append(f"{rel}: description is {len(p.desc)} characters (aim for 50-320)")
        for block in p.ld:
            try:
                json.loads(block)
            except ValueError as exc:
                problems.append(f"{rel}: structured data is not valid JSON ({exc})")
        for href in p.links:
            parts = urlsplit(href)
            if parts.scheme or href.startswith(("mailto:", "//")):
                continue
            if not parts.path:  # same-page anchor
                if parts.fragment and parts.fragment not in p.ids:
                    problems.append(f"{rel}: anchor #{parts.fragment} not found")
                continue
            target = (path.parent / unquote(parts.path)).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.exists():
                problems.append(f"{rel}: broken link {href}")
            elif parts.fragment and target.suffix == ".html" and target in parsed and parts.fragment not in parsed[target].ids:
                problems.append(f"{rel}: anchor {href} not found")
    print(f"Checked {len(pages)} pages.")
    if problems:
        print("\n".join(problems[:200]))
        print(f"{len(problems)} problem(s).")
        sys.exit(1)
    print("No problems found.")


if __name__ == "__main__":
    main()
