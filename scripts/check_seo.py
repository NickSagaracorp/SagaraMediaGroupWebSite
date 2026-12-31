#!/usr/bin/env python3
"""Validate Hallazgo 3, Hallazgos 6–19, and Round 2 SEO/AEO checks against public/."""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public"
SITE = "https://sagaramediagroup.com"
ORG_ID = "https://sagaramediagroup.com/#organization"
ARTICLE_PAGES = {
    "digital/hispanic-businesses-georgia/index.html",
    "es/digital/negocios-hispanos-georgia/index.html",
}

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

NEW_PAGES = {
    "ai-automation/marketing-automation/index.html",
    "digital/advertising/index.html",
    "digital/lead-generation/index.html",
    "es/digital/generacion-de-leads/index.html",
    "digital/hispanic-businesses-georgia/index.html",
    "es/digital/negocios-hispanos-georgia/index.html",
    "about/index.html",
    "es/nosotros/index.html",
    "testimonials/index.html",
    "es/testimonios/index.html",
    "digital/index.html",
    "es/digital/index.html",
    "crm-steps/index.html",
    "es/crm-steps/index.html",
}

FAQ_REQUIRED = {
    "ai-automation/lead-response/index.html",
    "es/automatizacion-ia/respuesta-a-leads/index.html",
    "ai-automation/ai-receptionist/index.html",
    "es/automatizacion-ia/recepcionista-ia/index.html",
    "ai-automation/document-processing/index.html",
    "es/automatizacion-ia/procesamiento-de-documentos/index.html",
    "ai-automation/marketing-automation/index.html",
    "es/automatizacion-ia/automatizacion-de-marketing/index.html",
    "digital/index.html",
    "es/digital/index.html",
    "digital/lead-generation/index.html",
    "es/digital/generacion-de-leads/index.html",
    "digital/hispanic-businesses-georgia/index.html",
    "es/digital/negocios-hispanos-georgia/index.html",
    "crm-steps/index.html",
    "es/crm-steps/index.html",
    "digital/advertising/index.html",
    "es/digital/publicidad/index.html",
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
        self.h1 = 0
        self.hrefs: list[str] = []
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
        if tag == "h1":
            self.h1 += 1
        if tag == "a" and data.get("href"):
            self.hrefs.append(data["href"])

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
    candidate = PUBLIC / path.lstrip("/")
    if candidate.is_dir():
        return candidate / "index.html"
    if candidate.exists():
        return candidate
    return PUBLIC / path.lstrip("/") / "index.html"


def walk_nodes(obj: object):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk_nodes(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk_nodes(value)


def schema_types(parsed: list[object]) -> set[str]:
    types: set[str] = set()
    for item in parsed:
        if isinstance(item, dict):
            if "@type" in item:
                value = item["@type"]
                if isinstance(value, list):
                    types.update(value)
                else:
                    types.add(value)
            for node in item.get("@graph") or []:
                if isinstance(node, dict) and node.get("@type"):
                    types.add(node["@type"])
    return types


def local_href_target(href: str) -> Path | None:
    if href.startswith(("http://", "https://", "mailto:", "tel:", "#")):
        return None
    path = href.split("?", 1)[0].split("#", 1)[0]
    if not path.startswith("/"):
        return None
    if path.endswith("/"):
        return PUBLIC / path.lstrip("/") / "index.html"
    file_path = PUBLIC / path.lstrip("/")
    if file_path.suffix:
        return file_path
    return PUBLIC / path.lstrip("/") / "index.html"


def main() -> int:
    errors: list[str] = []
    pairs = sitemap_pairs()

    try:
        ET.parse(PUBLIC / "sitemap.xml")
    except ET.ParseError as exc:
        fail(errors, f"sitemap.xml is not valid XML: {exc}")

    redirects = (PUBLIC / "_redirects").read_text(encoding="utf-8")
    for rule in (
        "/appointments  /contact/  301",
        "/appointments/  /contact/  301",
        "/software/free-audit  /software/executive-diagnostic/  301",
        "/software/free-audit/  /software/executive-diagnostic/  301",
        "/es/software/auditoria-gratuita  /es/software/diagnostico-ejecutivo/  301",
        "/es/software/auditoria-gratuita/  /es/software/diagnostico-ejecutivo/  301",
    ):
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
    if "Content-Security-Policy:" not in headers:
        fail(errors, "Content-Security-Policy header missing")
    if not (PUBLIC / "favicon.ico").exists():
        fail(errors, "public/favicon.ico missing")

    html_pages = sorted(PUBLIC.rglob("*.html"))
    for path in html_pages:
        rel = path.relative_to(PUBLIC).as_posix()
        raw = path.read_text(encoding="utf-8")
        page = parse_page(path)
        url = page_url(path) if path.name == "index.html" else None

        if page.h1 != 1:
            fail(errors, f"{rel} has {page.h1} h1 tags")

        if path.name == "index.html":
            if page.canonical != url:
                fail(errors, f"{rel} canonical is {page.canonical}, expected {url}")
            expected = pairs.get(url or "", {})
            got = {lang: href for lang, href in page.hreflang}
            if set(got) != {"en", "es", "x-default"}:
                fail(errors, f"{rel} hreflang langs {sorted(got)}")
            for lang, href in expected.items():
                if got.get(lang) != href:
                    fail(errors, f"{rel} hreflang {lang} is {got.get(lang)}, expected {href}")
            if url not in pairs:
                fail(errors, f"{rel} missing from sitemap")
            for line in raw.splitlines():
                if 'rel="alternate"' in line and "hreflang=" in line and line.count("<link") != 1:
                    fail(errors, f"{rel} hreflang is not single-line: {line.strip()}")
                if 'rel="alternate"' in line and "hreflang=" in line and not line.strip().endswith("/>"):
                    fail(errors, f"{rel} hreflang tag is not single-line: {line.strip()}")

        title = (page.title or "").strip()
        desc = (page.description or "").strip()
        limits = HALLAZGO_12.get(rel, {})
        if "desc_max" in limits and len(desc) > limits["desc_max"]:
            fail(errors, f"{rel} description length {len(desc)}")
        if "title_max" in limits and len(title) > limits["title_max"]:
            fail(errors, f"{rel} title length {len(title)}")
        if desc and len(desc) > 160:
            fail(errors, f"{rel} description still over 160 ({len(desc)})")
        if rel in NEW_PAGES and len(title) > 70:
            fail(errors, f"{rel} new-page title length {len(title)}")
        if title and len(title) > 60:
            fail(errors, f"{rel} title length {len(title)} exceeds 60")
        if rel in ARTICLE_PAGES and "Sagara" not in title:
            fail(errors, f"{rel} title missing Sagara")

        parsed = []
        for raw_schema in page.schemas:
            try:
                parsed.append(json.loads(raw_schema))
            except json.JSONDecodeError as exc:
                fail(errors, f"{rel} invalid JSON-LD: {exc}")

        types = schema_types(parsed)
        for item in parsed:
            for node in walk_nodes(item):
                node_type = node.get("@type")
                types_for_node = node_type if isinstance(node_type, list) else [node_type]
                if "Organization" in types_for_node and node.get("@id") != ORG_ID:
                    fail(errors, f"{rel} Organization missing canonical @id")
                if node_type == "Article":
                    if node.get("datePublished") != "2026-12-21" or node.get("dateModified") != "2026-12-21":
                        fail(errors, f"{rel} Article missing datePublished/dateModified")
        if rel in ARTICLE_PAGES:
            articles = [
                node
                for item in parsed
                for node in walk_nodes(item)
                if node.get("@type") == "Article"
            ]
            if not articles:
                fail(errors, f"{rel} missing Article JSON-LD")
            for article in articles:
                if article.get("datePublished") != "2026-12-21":
                    fail(errors, f"{rel} Article datePublished is {article.get('datePublished')}")
                if article.get("dateModified") != "2026-12-21":
                    fail(errors, f"{rel} Article dateModified is {article.get('dateModified')}")
        if rel in FAQ_REQUIRED:
            if "FAQPage" not in types:
                fail(errors, f"{rel} missing FAQPage JSON-LD")
            if 'id="faq"' not in raw:
                fail(errors, f"{rel} missing visible FAQ section")

        if rel in {"index.html", "es/index.html", "about/index.html", "es/nosotros/index.html"}:
            graph = next((item.get("@graph") for item in parsed if isinstance(item, dict) and "@graph" in item), None)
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
                person = next(node for node in graph if node.get("@type") == "Person")
                if person.get("name") != "Nicolás Rodríguez":
                    fail(errors, f"{rel} Person name mismatch")

        if rel in {"crm-steps/index.html", "es/crm-steps/index.html"}:
            if "BreadcrumbList" not in types or "SoftwareApplication" not in types or "FAQPage" not in types:
                fail(errors, f"{rel} schema types {sorted(types)}")
            app = next(item for item in parsed if isinstance(item, dict) and item.get("@type") == "SoftwareApplication")
            for banned in ("offers", "aggregateRating", "datePublished", "releaseDate"):
                if banned in app:
                    fail(errors, f"{rel} SoftwareApplication includes unverified {banned}")

        if rel in {"digital/index.html", "es/digital/index.html", "digital/lead-generation/index.html", "es/digital/generacion-de-leads/index.html"}:
            for needed in ("Service", "FAQPage", "BreadcrumbList"):
                if needed not in types:
                    fail(errors, f"{rel} missing {needed}")

        if rel in {"about/index.html", "es/nosotros/index.html"}:
            for needed in ("Organization", "Person", "BreadcrumbList"):
                if needed not in types:
                    fail(errors, f"{rel} missing {needed}")

        if rel.endswith("index.html") or rel == "404.html":
            about_href = "/es/nosotros/" if rel.startswith("es/") else "/about/"
            if about_href not in raw:
                fail(errors, f"{rel} missing About/Nosotros navigation link")

        for href in page.hrefs:
            target = local_href_target(href)
            if target is None:
                continue
            if not target.exists():
                fail(errors, f"{rel} broken internal link {href}")

        if rel == "es/automatizacion-ia/automatizacion-de-marketing/index.html":
            if page.lang_switch != "/ai-automation/marketing-automation/":
                fail(errors, f"{rel} language switcher is {page.lang_switch}")
        if rel == "es/digital/publicidad/index.html":
            if page.lang_switch != "/digital/advertising/":
                fail(errors, f"{rel} language switcher is {page.lang_switch}")

    for loc, alts in pairs.items():
        if set(alts) != {"en", "es", "x-default"}:
            fail(errors, f"sitemap {loc} hreflang langs {sorted(alts)}")
        target = local_path_for_url(loc)
        if not target.exists():
            fail(errors, f"sitemap URL has no local file: {loc}")
        other = alts.get("es") if loc == alts.get("en") else alts.get("en")
        if other and other in pairs:
            back = pairs[other]
            if back.get("en") != alts.get("en") or back.get("es") != alts.get("es"):
                fail(errors, f"sitemap pair is not bidirectional for {loc}")

    if errors:
        print("SEO check failed:")
        for item in errors:
            print(" -", item)
        return 1
    print("SEO check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
