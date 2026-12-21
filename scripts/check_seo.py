#!/usr/bin/env python3
"""Validate Hallazgo 3 and Hallazgos 6–12 against the static site in public/."""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
SITE = "https://sagaramediagroup.com"

HALLAZGO_12 = {
    "index.html": {"desc_max": 160},
    "es/index.html": {"desc_max": 160},
    "software/index.html": {"desc_max": 160},
    "es/software/index.html": {"desc_max": 160, "title_max": 65},
    "es/software/integracion-quickbooks/index.html": {"desc_max": 160},
    "software/custom-crm-development/index.html": {"desc_max": 160},
    "es/software/crm-a-medida/index.html": {"desc_max": 160},
    "es/automatizacion-ia/index.html": {"desc_max": 160},
    "software/api-integration/index.html": {"title_max": 65},
}

SPANISH_ONLY = {
    "es/automatizacion-ia/automatizacion-de-marketing/index.html": "/ai-automation/",
    "es/digital/publicidad/index.html": "/digital/",
}


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hreflang: list[tuple[str, str]] = []
        self.canonical: str | None = None
        self.title: str | None = None
        self.description: str | None = None
        self.schemas: list[str] = []
        self.lang_switch: str | None = None
        self._in_title = False
        self._in_ld = False
        self._ld = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        if tag == "link" and data.get("rel") == "alternate" and data.get("hreflang"):
            self.hreflang.append((data["hreflang"], data.get("href") or ""))
        if tag == "link" and data.get("rel") == "canonical":
            self.canonical = data.get("href")
        if tag == "meta" and data.get("name") == "description":
            self.description = data.get("content")
        if tag == "title":
            self._in_title = True
        if tag == "script" and data.get("type") == "application/ld+json":
            self._in_ld = True
            self._ld = ""
        if tag == "a" and data.get("class") == "lang-switch":
            self.lang_switch = data.get("href")

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title = (self.title or "") + data
        if self._in_ld:
            self._ld += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self._in_title = False
        if tag == "script" and self._in_ld:
            self._in_ld = False
            self.schemas.append(self._ld)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def parse_page(path: Path) -> PageParser:
    parser = PageParser()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def sitemap_pairs() -> dict[str, dict[str, str]]:
    xml = (PUBLIC / "sitemap.xml").read_text(encoding="utf-8")
    pairs: dict[str, dict[str, str]] = {}
    for block in re.findall(r"<url>(.*?)</url>", xml, re.S):
        loc = re.search(r"<loc>(.*?)</loc>", block).group(1)
        pairs[loc] = dict(re.findall(r'hreflang="([^"]+)" href="([^"]+)"', block))
    return pairs


def page_url(path: Path) -> str:
    rel = path.relative_to(PUBLIC).as_posix()
    if rel == "index.html":
        return f"{SITE}/"
    return f"{SITE}/{rel[: -len('index.html')]}"


def local_path_for_url(url: str) -> Path:
    path = urlparse(url).path
    if path.endswith("/"):
        return PUBLIC / path.lstrip("/") / "index.html"
    return PUBLIC / path.lstrip("/")


def main() -> int:
    errors: list[str] = []
    pairs = sitemap_pairs()

    redirects = (PUBLIC / "_redirects").read_text(encoding="utf-8")
    for rule in ("/appointments  /contact/  301", "/appointments/  /contact/  301"):
        if rule not in redirects:
            fail(errors, f"missing redirect rule: {rule}")

    llms = PUBLIC / "llms.txt"
    if not llms.exists():
        fail(errors, "llms.txt missing")
    else:
        for url in re.findall(r"\((https://sagaramediagroup.com[^)]+)\)", llms.read_text(encoding="utf-8")):
            target = local_path_for_url(url)
            if not target.exists():
                fail(errors, f"llms.txt URL has no local file: {url}")

    headers = (PUBLIC / "_headers").read_text(encoding="utf-8")
    if "Content-Type: text/plain; charset=utf-8" not in headers:
        fail(errors, "llms.txt Content-Type header missing")

    for path in sorted(PUBLIC.rglob("index.html")):
        rel = path.relative_to(PUBLIC).as_posix()
        page = parse_page(path)
        url = page_url(path)
        expected = pairs.get(url, {})
        got = {lang: href for lang, href in page.hreflang}
        if rel in SPANISH_ONLY:
            if got:
                fail(errors, f"{rel} should not declare hreflang pairs")
            if page.lang_switch != SPANISH_ONLY[rel]:
                fail(errors, f"{rel} language switcher is {page.lang_switch}")
        else:
            if set(got) != {"en", "es", "x-default"}:
                fail(errors, f"{rel} hreflang langs {sorted(got)}")
            for lang, href in expected.items():
                if got.get(lang) != href:
                    fail(errors, f"{rel} hreflang {lang} is {got.get(lang)}, expected {href}")

        title = (page.title or "").strip()
        desc = (page.description or "").strip()
        limits = HALLAZGO_12.get(rel, {})
        if "desc_max" in limits and len(desc) > limits["desc_max"]:
            fail(errors, f"{rel} description length {len(desc)}")
        if "title_max" in limits and len(title) > limits["title_max"]:
            fail(errors, f"{rel} title length {len(title)}")
        if len(desc) > 160:
            fail(errors, f"{rel} description still over 160 ({len(desc)})")

        parsed = []
        for raw in page.schemas:
            try:
                parsed.append(json.loads(raw))
            except json.JSONDecodeError as exc:
                fail(errors, f"{rel} invalid JSON-LD: {exc}")

        if rel in {"index.html", "es/index.html"}:
            graph = next((item.get("@graph") for item in parsed if "@graph" in item), None)
            if not graph:
                fail(errors, f"{rel} missing Organization @graph")
            else:
                org = next(node for node in graph if node.get("@type") == "Organization")
                if org.get("legalName") != "Sagara Media Group LLC":
                    fail(errors, f"{rel} legalName mismatch")
                same_as = org.get("sameAs") or []
                for required in (
                    "https://www.linkedin.com/company/sagaramediagroup",
                    "https://www.youtube.com/@LaAcademiaNico",
                ):
                    if required not in same_as:
                        fail(errors, f"{rel} missing sameAs {required}")
                address = org.get("address") or {}
                if address.get("addressLocality") != "Buford" or address.get("addressRegion") != "GA":
                    fail(errors, f"{rel} address mismatch")

        if rel in {"crm-steps/index.html", "es/crm-steps/index.html"}:
            types = [item.get("@type") for item in parsed]
            if "BreadcrumbList" not in types or "SoftwareApplication" not in types:
                fail(errors, f"{rel} schema types {types}")
            app = next(item for item in parsed if item.get("@type") == "SoftwareApplication")
            for banned in ("offers", "aggregateRating", "datePublished", "releaseDate"):
                if banned in app:
                    fail(errors, f"{rel} SoftwareApplication includes unverified {banned}")

    if errors:
        print("SEO check failed:")
        for item in errors:
            print(" -", item)
        return 1
    print("SEO check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
