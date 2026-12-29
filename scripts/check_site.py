#!/usr/bin/env python3
"""Security, privacy, link, and structure checks for accentresearch.dev.

Runs in both GitHub Actions CI and Cloudflare Workers Builds (`build_command`)
using only the Python 3 standard library.
"""
from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"

REQUIRED_PAGES = [
    PUBLIC / "index.html",
    PUBLIC / "404.html",
    PUBLIC / "privacy" / "index.html",
    PUBLIC / "support" / "index.html",
    PUBLIC / "cursive" / "index.html",
    PUBLIC / "cursive" / "details" / "index.html",
    PUBLIC / "cursive" / "privacy" / "index.html",
    PUBLIC / "robots.txt",
    PUBLIC / "sitemap.xml",
    PUBLIC / "llms.txt",
    PUBLIC / "_headers",
    PUBLIC / "style.css",
]

SITE_LOCALES = ("en", "ar", "de", "es", "fr", "hi", "it", "ja", "ko", "nl", "pl", "pt", "ru", "th", "tr", "uk", "zh-Hans", "zh-Hant")
EXPECTED_HREFLANGS = set(SITE_LOCALES) | {"x-default"}

ALLOWED_PUBLIC_SUFFIXES = {".html", ".css", ".png", ".svg", ".ico", ".webp", ".txt", ".xml"}
VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
FORBIDDEN_ELEMENTS = {"iframe", "object", "embed", "form", "base", "applet"}
SECRET_OR_PATH_PATTERNS = [
    re.compile(r"/Users/[A-Za-z0-9._-]+"),
    re.compile(r"/home/[A-Za-z0-9._-]+"),
    re.compile(r"BEGIN [A-Z0-9 ]*PRIVATE KEY"),
    re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,})\b"),
]


class StrictSiteHTMLParser(HTMLParser):
    def __init__(self, path: Path) -> None:
        super().__init__(convert_charrefs=False)
        self.path = path
        self.errors: list[str] = []
        self.has_doctype = False
        self.has_html_lang = False
        self.has_charset = False
        self.has_viewport = False
        self.has_title = False
        self.has_description = False
        self.in_title = False
        self.title_text: list[str] = []
        self.in_json_ld = False
        self.json_ld_chunks: list[str] = []
        self.canonical_hrefs: list[tuple[str, int]] = []
        self.alternate_links: list[tuple[str, str, int]] = []
        self.stack: list[tuple[str, int]] = []
        self.links: list[tuple[str, str, int]] = []

    def handle_decl(self, decl: str) -> None:
        if decl.strip().lower() == "doctype html":
            self.has_doctype = True

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        line = self.getpos()[0]
        lower = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if lower == "script":
            if attr_map == {"type": "application/ld+json"}:
                self.in_json_ld = True
                self.json_ld_chunks = []
            else:
                self.errors.append(
                    f"{self.path}:{line}: forbidden <script> element (only data-only <script type=\"application/ld+json\"> is permitted)"
                )
        elif lower in FORBIDDEN_ELEMENTS:
            self.errors.append(f"{self.path}:{line}: forbidden <{lower}> element (site allows no scripts, embeds, or forms)")

        for attr_name in attr_map:
            if attr_name.startswith("on"):
                self.errors.append(f"{self.path}:{line}: forbidden inline event handler '{attr_name}'")
            if attr_name == "style":
                self.errors.append(f"{self.path}:{line}: forbidden inline style attribute (violates CSP style-src 'self')")

        if lower == "html" and attr_map.get("lang"):
            self.has_html_lang = True
        elif lower == "meta":
            if attr_map.get("charset", "").lower() == "utf-8":
                self.has_charset = True
            if attr_map.get("name", "").lower() == "viewport" and "width=device-width" in attr_map.get("content", ""):
                self.has_viewport = True
            if attr_map.get("name", "").lower() == "description" and attr_map.get("content", "").strip():
                self.has_description = True
            if attr_map.get("http-equiv", "").lower() == "refresh":
                self.errors.append(f"{self.path}:{line}: forbidden meta refresh")
        elif lower == "title":
            self.in_title = True

        is_canonical = lower == "link" and attr_map.get("rel", "").lower() == "canonical"
        is_alternate_hreflang = (
            lower == "link"
            and attr_map.get("rel", "").lower() == "alternate"
            and "hreflang" in attr_map
        )
        if is_canonical:
            self.canonical_hrefs.append((attr_map.get("href", ""), line))
        elif is_alternate_hreflang:
            self.alternate_links.append((attr_map.get("hreflang", ""), attr_map.get("href", ""), line))
        else:
            for url_attr in ("href", "src"):
                if url_attr in attr_map:
                    self.links.append((lower, attr_map[url_attr], line))
            if "srcset" in attr_map:
                for candidate in attr_map["srcset"].split(","):
                    parts = candidate.strip().split()
                    if parts:
                        self.links.append((lower, parts[0], line))

        if lower not in VOID_ELEMENTS:
            self.stack.append((lower, line))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)
        lower = tag.lower()
        if lower not in VOID_ELEMENTS and self.stack and self.stack[-1][0] == lower:
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        line = self.getpos()[0]
        lower = tag.lower()
        if lower == "title":
            self.in_title = False
            if "".join(self.title_text).strip():
                self.has_title = True
        elif lower == "script" and self.in_json_ld:
            raw_json = "".join(self.json_ld_chunks).strip()
            self.in_json_ld = False
            self.json_ld_chunks = []
            if not raw_json:
                self.errors.append(f"{self.path}:{line}: empty <script type=\"application/ld+json\"> block")
            else:
                try:
                    parsed = json.loads(raw_json)
                    if not isinstance(parsed, dict):
                        self.errors.append(f"{self.path}:{line}: JSON-LD root must be a JSON object")
                except json.JSONDecodeError as exc:
                    self.errors.append(f"{self.path}:{line}: invalid JSON-LD ({exc})")
        if lower in VOID_ELEMENTS:
            self.errors.append(f"{self.path}:{line}: unexpected closing tag </{lower}> on void element")
            return
        if not self.stack or self.stack[-1][0] != lower:
            expected = self.stack[-1][0] if self.stack else "nothing"
            self.errors.append(f"{self.path}:{line}: mismatched </{lower}> (expected </{expected}>)")
            return
        self.stack.pop()

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_text.append(data)
        if self.in_json_ld:
            self.json_ld_chunks.append(data)


def resolve_internal_target(url: str) -> bool:
    clean = url.split("#", 1)[0].split("?", 1)[0]
    if not clean.startswith("/"):
        return False
    rel = clean.lstrip("/")
    if not rel:
        return (PUBLIC / "index.html").is_file()
    candidate = (PUBLIC / rel).resolve()
    try:
        candidate.relative_to(PUBLIC.resolve())
    except ValueError:
        return False
    if clean.endswith("/"):
        return (candidate / "index.html").is_file()
    return candidate.is_file()


def check_public_tree(errors: list[str]) -> None:
    for required in REQUIRED_PAGES:
        if not required.is_file():
            errors.append(f"missing required site file: {required.relative_to(ROOT)}")

    for item in PUBLIC.rglob("*"):
        rel = item.relative_to(ROOT)
        if any(part.startswith(".") for part in item.relative_to(PUBLIC).parts):
            errors.append(f"unexpected dotfile inside public/: {rel}")
            continue
        if item.is_dir():
            continue
        if item == PUBLIC / "_headers":
            continue
        if item.suffix.lower() not in ALLOWED_PUBLIC_SUFFIXES:
            errors.append(f"disallowed file type inside public/: {rel}")

    sitemap_path = PUBLIC / "sitemap.xml"
    if sitemap_path.is_file():
        try:
            root = ET.fromstring(sitemap_path.read_text(encoding="utf-8"))
        except ET.ParseError as exc:
            errors.append(f"public/sitemap.xml: invalid XML ({exc})")
        else:
            ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
            locs = [el.text.strip() for el in root.findall(f".//{ns}loc") if el.text and el.text.strip()]
            if len(locs) < 6:
                errors.append(f"public/sitemap.xml: expected at least 6 <loc> entries, found {len(locs)}")
            for loc in locs:
                if not loc.startswith("https://accentresearch.dev/"):
                    errors.append(f"public/sitemap.xml: unexpected URL {loc!r}")
                else:
                    path_part = "/" + loc.removeprefix("https://accentresearch.dev/")
                    if path_part == "/404.html" or not resolve_internal_target(path_part):
                        errors.append(f"public/sitemap.xml: broken or disallowed target {loc!r}")


def check_html_and_links(errors: list[str]) -> None:
    for html_path in sorted(PUBLIC.rglob("*.html")):
        rel = html_path.relative_to(ROOT)
        text = html_path.read_text(encoding="utf-8")
        parser = StrictSiteHTMLParser(rel)
        parser.feed(text)
        parser.close()
        errors.extend(parser.errors)
        if parser.stack:
            tag, line = parser.stack[-1]
            errors.append(f"{rel}:{line}: unclosed <{tag}>")
        if not parser.has_doctype:
            errors.append(f"{rel}: missing <!DOCTYPE html>")
        if not parser.has_html_lang:
            errors.append(f"{rel}: missing <html lang=\"...\">")
        if not parser.has_charset:
            errors.append(f"{rel}: missing <meta charset=\"utf-8\">")
        if not parser.has_viewport:
            errors.append(f"{rel}: missing responsive <meta name=\"viewport\">")
        if not parser.has_title:
            errors.append(f"{rel}: missing non-empty <title>")
        if not parser.has_description:
            errors.append(f"{rel}: missing non-empty <meta name=\"description\">")
        if html_path == PUBLIC / "404.html":
            if parser.canonical_hrefs:
                errors.append(f"{rel}: 404.html must not declare a canonical URL")
        else:
            expected_canonical = (
                "https://accentresearch.dev/"
                if html_path == PUBLIC / "index.html"
                else f"https://accentresearch.dev/{html_path.parent.relative_to(PUBLIC).as_posix()}/"
            )
            if len(parser.canonical_hrefs) != 1 or parser.canonical_hrefs[0][0] != expected_canonical:
                errors.append(
                    f"{rel}: expected canonical {expected_canonical!r}, found {[href for href, _ in parser.canonical_hrefs]!r}"
                )
            seen_hreflangs: set[str] = set()
            for hreflang, alt_href, alt_line in parser.alternate_links:
                if hreflang in seen_hreflangs:
                    errors.append(f"{rel}:{alt_line}: duplicate alternate hreflang {hreflang!r}")
                seen_hreflangs.add(hreflang)
                if not alt_href.startswith("https://accentresearch.dev/"):
                    errors.append(f"{rel}:{alt_line}: unexpected alternate href {alt_href!r}")
                else:
                    path_part = "/" + alt_href.removeprefix("https://accentresearch.dev/")
                    if not resolve_internal_target(path_part):
                        errors.append(f"{rel}:{alt_line}: broken alternate target {alt_href!r}")
            if seen_hreflangs != EXPECTED_HREFLANGS:
                missing_hl = sorted(EXPECTED_HREFLANGS - seen_hreflangs)
                extra_hl = sorted(seen_hreflangs - EXPECTED_HREFLANGS)
                errors.append(f"{rel}: hreflang mismatch missing={missing_hl} extra={extra_hl}")

        for tag, target, line in parser.links:
            lower_target = target.lower().strip()
            if lower_target.startswith(("javascript:", "data:", "vbscript:")):
                errors.append(f"{rel}:{line}: forbidden URI scheme in {target!r}")
                continue
            if tag in ("link", "img", "source"):
                if lower_target.startswith(("http://", "https://", "//")):
                    errors.append(f"{rel}:{line}: external subresource {target!r} is forbidden (self-hosted assets only)")
                    continue
            if lower_target.startswith("mailto:"):
                if not lower_target.endswith("@accentresearch.dev"):
                    errors.append(f"{rel}:{line}: unexpected mailto domain in {target!r}")
                continue
            if lower_target.startswith(("http://", "https://")):
                if lower_target.startswith("http://"):
                    errors.append(f"{rel}:{line}: insecure http:// link {target!r}")
                continue
            if not resolve_internal_target(target):
                errors.append(f"{rel}:{line}: broken internal reference {target!r}")


def check_css(errors: list[str]) -> None:
    for css_path in sorted(PUBLIC.rglob("*.css")):
        rel = css_path.relative_to(ROOT)
        text = css_path.read_text(encoding="utf-8")
        if "@import" in text.lower():
            errors.append(f"{rel}: @import is forbidden")
        for match in re.finditer(r"url\(\s*['\"]?([^'\")\s]+)", text, flags=re.IGNORECASE):
            url = match.group(1)
            if url.lower().startswith(("http://", "https://", "//", "javascript:", "data:")):
                errors.append(f"{rel}: external or data CSS url({url}) is forbidden")
            elif not resolve_internal_target(url if url.startswith("/") else f"/{url}"):
                errors.append(f"{rel}: broken CSS asset reference {url!r}")
        if text.count("{") != text.count("}"):
            errors.append(f"{rel}: unbalanced '{{' and '}}' braces")


def check_headers(errors: list[str]) -> None:
    headers_path = PUBLIC / "_headers"
    if not headers_path.is_file():
        return
    text = headers_path.read_text(encoding="utf-8")
    required_snippets = [
        "Strict-Transport-Security: max-age=31536000; includeSubDomains",
        "X-Content-Type-Options: nosniff",
        "X-Frame-Options: DENY",
        "Referrer-Policy: no-referrer",
        "Permissions-Policy:",
        "default-src 'none'",
        "style-src 'self'",
        "base-uri 'none'",
        "form-action 'none'",
        "frame-ancestors 'none'",
    ]
    for snippet in required_snippets:
        if snippet not in text:
            errors.append(f"public/_headers: missing required security directive {snippet!r}")
    for unsafe in ("'unsafe-inline'", "'unsafe-eval'", "script-src *"):
        if unsafe in text:
            errors.append(f"public/_headers: forbidden CSP token {unsafe!r}")


def check_wrangler(errors: list[str]) -> None:
    wrangler_path = ROOT / "wrangler.jsonc"
    if not wrangler_path.is_file():
        errors.append("missing root wrangler.jsonc")
        return
    cleaned = re.sub(r"//.*", "", wrangler_path.read_text(encoding="utf-8"))
    data = json.loads(cleaned)
    if data.get("main") != "./src/index.js":
        errors.append("wrangler.jsonc: main must be './src/index.js'")
    if not (ROOT / "src" / "index.js").is_file():
        errors.append("missing edge locale router src/index.js")
    if data.get("workers_dev") is not False:
        errors.append("wrangler.jsonc: workers_dev must be false")
    if data.get("preview_urls") is not False:
        errors.append("wrangler.jsonc: preview_urls must be false")
    assets = data.get("assets", {})
    if assets.get("directory") != "./public":
        errors.append("wrangler.jsonc: assets.directory must be './public'")
    if assets.get("binding") != "ASSETS":
        errors.append("wrangler.jsonc: assets.binding must be 'ASSETS'")
    if assets.get("not_found_handling") != "404-page":
        errors.append("wrangler.jsonc: assets.not_found_handling must be '404-page'")
    required_routes = {
        "/",
        "/cursive/",
        "/cursive/details/",
        "/cursive/privacy/",
        "/support/",
        "/hydroponics/",
        "/privacy/",
    }
    configured_routes = set(assets.get("run_worker_first", []))
    missing_routes = sorted(required_routes - configured_routes)
    if missing_routes:
        errors.append(f"wrangler.jsonc: assets.run_worker_first missing {missing_routes}")


def check_hygiene(errors: list[str]) -> None:
    for path in ROOT.rglob("*"):
        if ".git" in path.parts or "node_modules" in path.parts or ".wrangler" in path.parts:
            continue
        if not path.is_file() or path.name == "check_site.py":
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        rel = path.relative_to(ROOT)
        for pattern in SECRET_OR_PATH_PATTERNS:
            if pattern.search(text):
                errors.append(f"{rel}: matched forbidden local path or secret pattern {pattern.pattern!r}")

    try:
        out = subprocess.check_output(
            ["git", "-C", str(ROOT), "log", "-n", "5", "--format=%h\t%an\t%ae"],
            text=True,
        )
        for line in out.strip().splitlines():
            sha, name, email = line.split("\t")
            if not (email.endswith("@accentresearch.dev") or email.endswith("@users.noreply.github.com")):
                errors.append(f"commit {sha} has non-LLC author email {email!r} ({name!r})")
    except Exception:
        pass


def main() -> int:
    errors: list[str] = []
    check_public_tree(errors)
    check_html_and_links(errors)
    check_css(errors)
    check_headers(errors)
    check_wrangler(errors)
    check_hygiene(errors)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("OK: site structure, links, CSP/HSTS headers, zero-JS policy, Wrangler config, and hygiene verified.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
