#!/usr/bin/env python3
"""Static QA for the 3DHS public website slice."""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "index.html"
REQUIRED_FILES = [
    ROOT / "field-command-banner.jpg",
    ROOT / "robots.txt",
    ROOT / "sitemap.xml",
    ROOT / "site-agent-manifest.json",
]

class LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str]]] = []
        self.ids: set[str] = set()
        self.text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {k: v or "" for k, v in attrs}
        self.tags.append((tag, data))
        if "id" in data:
            self.ids.add(data["id"])

    def handle_data(self, data: str) -> None:
        self.text.append(data)


def fail(msg: str) -> None:
    print(f"QA_FAIL {msg}")
    sys.exit(1)


def require(condition: bool, msg: str) -> None:
    if not condition:
        fail(msg)


def meta(parser: LinkParser, **attrs: str) -> list[dict[str, str]]:
    out = []
    for tag, data in parser.tags:
        if tag == "meta" and all(data.get(k) == v for k, v in attrs.items()):
            out.append(data)
    return out


def main() -> None:
    html = INDEX.read_text(encoding="utf-8")
    parser = LinkParser()
    parser.feed(html)
    text = " ".join(parser.text)

    for path in REQUIRED_FILES:
        require(path.exists(), f"missing required file: {path.name}")

    require("<title>3D Hardscape Solutions LLC" in html, "title missing brand")
    require(bool(meta(parser, name="description")), "meta description missing")
    require("rel=\"canonical\"" in html, "canonical link missing")
    require(bool(meta(parser, property="og:title")), "og:title missing")
    require(bool(meta(parser, property="og:description")), "og:description missing")
    require('application/ld+json' in html, "JSON-LD missing")
    require("@type\":\"LocalBusiness\"" in html, "LocalBusiness schema missing")
    require("Contractor AI Office" in text, "service lane missing: Contractor AI Office")
    require("3D Desert Design Visuals" in text, "service lane missing: 3D Desert Design Visuals")
    require("Content & Marketing Systems" in text, "service lane missing: Content & Marketing Systems")
    require("@media(max-width:900px)" in html and "@media(max-width:560px)" in html, "responsive breakpoints missing")
    require("site-agent-manifest.json" in [p.name for p in REQUIRED_FILES], "agent manifest not tracked")

    hrefs = [data.get("href", "") for tag, data in parser.tags if tag == "a"]
    require(any(h.startswith("tel:") for h in hrefs), "phone CTA missing")
    for href in hrefs:
        if href.startswith("#"):
            require(href[1:] in parser.ids, f"broken anchor: {href}")

    json.loads((ROOT / "site-agent-manifest.json").read_text(encoding="utf-8"))
    ET.parse(ROOT / "sitemap.xml")
    robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
    require("Sitemap:" in robots and "Allow: /" in robots, "robots.txt incomplete")

    print("QA_OK 3dhs static site content/seo/responsive/publish-prep checks passed")


if __name__ == "__main__":
    main()
