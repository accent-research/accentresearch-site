#!/usr/bin/env python3
"""Generates localized static HTML pages and multilingual sitemap.xml for accentresearch.dev.

Pure Python 3 standard library. Reads `scripts/i18n/<locale>.json` for all 18 locales matching
Cursive's UI localizations and writes static HTML pages into `public/` with zero JavaScript,
zero external assets, exact `html-validate` void-element formatting, RTL support for Arabic,
canonical links, and full `hreflang` alternates.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ROOT / "public"
I18N_DIR = ROOT / "scripts" / "i18n"
SITE_ORIGIN = "https://accentresearch.dev"

LOCALES: list[tuple[str, str, str]] = [
    ("en", "English", "ltr"),
    ("ar", "العربية", "rtl"),
    ("de", "Deutsch", "ltr"),
    ("es", "Español", "ltr"),
    ("fr", "Français", "ltr"),
    ("hi", "हिन्दी", "ltr"),
    ("it", "Italiano", "ltr"),
    ("ja", "日本語", "ltr"),
    ("ko", "한국어", "ltr"),
    ("nl", "Nederlands", "ltr"),
    ("pl", "Polski", "ltr"),
    ("pt", "Português", "ltr"),
    ("ru", "Русский", "ltr"),
    ("th", "ไทย", "ltr"),
    ("tr", "Türkçe", "ltr"),
    ("uk", "Українська", "ltr"),
    ("zh-Hans", "简体中文", "ltr"),
    ("zh-Hant", "繁體中文", "ltr"),
]
NATIVE_BY_CODE = {code: native for code, native, _ in LOCALES}
DIR_BY_CODE = {code: direction for code, _, direction in LOCALES}

PAGES: list[tuple[str, str, str]] = [
    ("home", "", "2026-12-24"),
    ("cursive", "cursive/", "2027-01-01"),
    ("details", "cursive/details/", "2027-01-01"),
    ("cursive_privacy", "cursive/privacy/", "2026-12-29"),
    ("support", "support/", "2026-12-24"),
    ("hydroponics", "hydroponics/", "2026-12-24"),
    ("privacy", "privacy/", "2026-12-24"),
]
INTERNAL_PAGE_PATHS = ("/", "/cursive/", "/cursive/details/", "/cursive/privacy/", "/support/", "/hydroponics/", "/privacy/")
HREF_RE = re.compile(r'href="(/[^"#?]*)(#[^"]*)?"')


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def locale_prefix(lang: str) -> str:
    return "" if lang == "en" else f"/{lang.lower()}"


def page_path(lang: str, rel_dir: str) -> str:
    prefix = locale_prefix(lang)
    if not rel_dir:
        return f"{prefix}/" if prefix else "/"
    return f"{prefix}/{rel_dir}"


def page_url(lang: str, rel_dir: str) -> str:
    return f"{SITE_ORIGIN}{page_path(lang, rel_dir)}"


def localize_html_links(fragment: str, lang: str) -> str:
    if lang == "en":
        return fragment

    def _replace(match: re.Match[str]) -> str:
        target, anchor = match.group(1), match.group(2) or ""
        if target in INTERNAL_PAGE_PATHS:
            return f'href="{locale_prefix(lang)}{target}{anchor}"'
        return match.group(0)

    return HREF_RE.sub(_replace, fragment)


def render_hreflangs(rel_dir: str) -> str:
    lines = [
        f'<link rel="alternate" hreflang="x-default" href="{page_url("en", rel_dir)}">'
    ]
    for code, _, _ in LOCALES:
        lines.append(f'<link rel="alternate" hreflang="{code}" href="{page_url(code, rel_dir)}">')
    return "\n".join(lines)


def render_lang_picker(current_lang: str, rel_dir: str, link_to_home: bool = False) -> str:
    current_label = NATIVE_BY_CODE[current_lang]
    items = []
    for code, native, direction in LOCALES:
        href = page_path(code, "" if link_to_home else rel_dir)
        current_attr = ' aria-current="page"' if (not link_to_home and code == current_lang) else ""
        items.append(
            f'<a href="{href}" hreflang="{code}" lang="{code}" dir="{direction}"{current_attr}>{esc(native)}</a>'
        )
    joined = "".join(items)
    return (
        f'<details class="lang-picker">'
        f'<summary>'
        f'<svg class="lang-icon" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">'
        f'<circle cx="12" cy="12" r="9"></circle>'
        f'<path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"></path>'
        f'</svg>'
        f'{esc(current_label)}'
        f'</summary>'
        f'<div class="lang-menu">{joined}</div>'
        f'</details>'
    )


def render_themed_img(
    light_src: str,
    dark_src: str,
    alt: str,
    width: int,
    height: int,
    extra_class: str = "",
    lazy: bool = False,
) -> str:
    cls_prefix = f"{extra_class} " if extra_class else ""
    lazy_attr = ' loading="lazy"' if lazy else ""
    esc_alt = esc(alt)
    return (
        f'<img class="{cls_prefix}theme-light" src="{light_src}" alt="{esc_alt}" '
        f'width="{width}" height="{height}"{lazy_attr}>'
        f'<img class="{cls_prefix}theme-dark" src="{dark_src}" alt="{esc_alt}" '
        f'width="{width}" height="{height}"{lazy_attr}>'
    )


def render_theme_toggle(toggle_label: str) -> str:
    label = esc(toggle_label)
    return (
        f'<input class="theme-toggle" id="theme-toggle" type="checkbox">'
        f'<label class="theme-btn" for="theme-toggle" title="{label}">'
        f'<span class="sr-only">{label}</span>'
        f'<svg class="theme-icon icon-moon" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">'
        f'<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"></path>'
        f'</svg>'
        f'<svg class="theme-icon icon-sun" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">'
        f'<circle cx="12" cy="12" r="4"></circle>'
        f'<path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41'
        f'M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"></path>'
        f'</svg>'
        f'</label>'
    )


def render_header(lang: str, data: dict, rel_dir: str, link_to_home: bool = False) -> str:
    nav = data["nav"]
    home_href = page_path(lang, "")
    hydro_href = page_path(lang, "hydroponics/")
    cursive_href = page_path(lang, "cursive/")
    support_href = page_path(lang, "support/")
    privacy_href = page_path(lang, "privacy/")
    picker = render_lang_picker(lang, rel_dir, link_to_home=link_to_home)
    toggle = render_theme_toggle(data["common"]["toggle_theme"])
    monogram = render_themed_img("/logo-monogram.svg", "/logo-monogram-dark.svg", "", 350, 512)
    return (
        "<header>\n"
        f'  <a class="name" href="{home_href}">{monogram}Accent Research</a>\n'
        f'  <nav><a href="{hydro_href}">{esc(nav["hydroponics"])}</a>'
        f'<a href="{cursive_href}">{esc(nav["cursive"])}</a>'
        f'<a href="{support_href}">{esc(nav["support"])}</a>'
        f'<a href="{privacy_href}">{esc(nav["privacy"])}</a></nav>\n'
        f'  <div class="header-tools">{picker}{toggle}</div>\n'
        "</header>"
    )


def render_page(
    lang: str,
    rel_dir: str,
    title: str,
    description: str,
    header_html: str,
    body_html: str,
    footer_text: str,
    extra_head: str = "",
) -> str:
    direction = DIR_BY_CODE[lang]
    canonical = page_url(lang, rel_dir)
    hreflangs = render_hreflangs(rel_dir)
    extra_block = f"{extra_head}\n" if extra_head else ""
    return (
        "<!DOCTYPE html>\n"
        f'<html lang="{lang}" dir="{direction}">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{esc(title)}</title>\n"
        f'<meta name="description" content="{esc(description)}">\n'
        f"{extra_block}"
        f'<link rel="canonical" href="{canonical}">\n'
        f"{hreflangs}\n"
        '<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">\n'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        '<link rel="stylesheet" href="/style.css">\n'
        "</head>\n"
        "<body>\n"
        f"{header_html}\n"
        "<main>\n"
        f"{body_html}\n"
        "</main>\n"
        "<footer>\n"
        f"  <p>{esc(footer_text)}</p>\n"
        "</footer>\n"
        "</body>\n"
        "</html>\n"
    )


def build_home(lang: str, data: dict) -> str:
    page = data["home"]
    common = data["common"]
    url = page_url(lang, "")
    extra_head = "\n".join([
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Accent Research">',
        f'<meta property="og:title" content="{esc(page["title"])}">',
        f'<meta property="og:description" content="{esc(page["description"])}">',
        f'<meta property="og:url" content="{url}">',
        '<script type="application/ld+json">',
        json.dumps({
            "@context": "https://schema.org",
            "@graph": [
                {
                    "@type": "Organization",
                    "name": "Accent Research LLC",
                    "url": f"{SITE_ORIGIN}/",
                    "logo": f"{SITE_ORIGIN}/apple-touch-icon.png",
                    "sameAs": ["https://github.com/accent-research"],
                },
                {
                    "@type": "WebSite",
                    "name": "Accent Research",
                    "url": url,
                    "inLanguage": lang,
                },
            ],
        }, ensure_ascii=False, indent=2),
        "</script>",
    ])
    home_logo = render_themed_img("/logo.svg", "/logo-dark.svg", "Accent Research LLC", 1117, 512)
    body = "\n".join([
        f'<h1 class="logo">{home_logo}</h1>',
        f'<p class="lead">{esc(page["lead"])}</p>',
        "",
        f'<h2>{esc(page["hydro_h2"])}</h2>',
        f'<p>{esc(page["hydro_p"])}</p>',
        f'<p><a href="{page_path(lang, "hydroponics/")}">{esc(page["hydro_link"])}</a></p>',
        "",
        f'<h2>{esc(page["cursive_h2"])}</h2>',
        f'<p>{localize_html_links(page["cursive_p"], lang)}</p>',
        f'<p><a href="{page_path(lang, "cursive/")}">{esc(common["about_cursive"])}</a> · '
        f'<a href="https://apps.apple.com/app/cursive-swipe/id6834829912">{esc(common["app_store"])}</a> · '
        f'<a href="https://github.com/accent-research/cursive">{esc(common["github"])}</a> · '
        f'<a href="{page_path(lang, "cursive/privacy/")}">{esc(common["cursive_privacy_policy"])}</a></p>',
        "",
        f'<h2>{esc(page["contact_h2"])}</h2>',
        f'<p>{localize_html_links(page["contact_p"], lang)}</p>',
    ])
    return render_page(
        lang, "", page["title"], page["description"],
        render_header(lang, data, ""), body, data["footer"], extra_head,
    )


def build_cursive(lang: str, data: dict) -> str:
    page = data["cursive"]
    common = data["common"]
    url = page_url(lang, "cursive/")
    media_dir = "/cursive/media" if lang == "en" else f"/cursive/media/{lang}"
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "MobileApplication",
                "name": "Cursive Swipe Keyboard",
                "alternateName": ["Cursive Swipe", "Cursive"],
                "url": url,
                "inLanguage": lang,
                "downloadUrl": "https://apps.apple.com/app/cursive-swipe/id6834829912",
                "installUrl": "https://apps.apple.com/app/cursive-swipe/id6834829912",
                "operatingSystem": page["ld_os"],
                "applicationCategory": "UtilitiesApplication",
                "softwareVersion": "1.2",
                "license": "https://www.apache.org/licenses/LICENSE-2.0",
                "isAccessibleForFree": False,
                "image": f"{SITE_ORIGIN}{media_dir}/swiping-dark.webp",
                "description": page["description"],
                "author": {
                    "@type": "Organization",
                    "name": "Accent Research LLC",
                    "url": f"{SITE_ORIGIN}/",
                },
                "offers": {
                    "@type": "Offer",
                    "price": "2.99",
                    "priceCurrency": "USD",
                    "availability": "https://schema.org/InStock",
                    "url": "https://apps.apple.com/app/cursive-swipe/id6834829912",
                },
            },
            {
                "@type": "FAQPage",
                "inLanguage": lang,
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": item["q"],
                        "acceptedAnswer": {"@type": "Answer", "text": item["a_text"]},
                    }
                    for item in page["faq"]
                ],
            },
        ],
    }
    extra_head = "\n".join([
        '<meta name="apple-itunes-app" content="app-id=6834829912">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Accent Research">',
        f'<meta property="og:title" content="{esc(page["title"])}">',
        f'<meta property="og:description" content="{esc(page["og_description"])}">',
        f'<meta property="og:url" content="{url}">',
        f'<meta property="og:image" content="{SITE_ORIGIN}{media_dir}/swiping-dark.webp">',
        '<meta property="og:image:width" content="600">',
        '<meta property="og:image:height" content="1304">',
        f'<meta property="og:image:alt" content="{esc(page["og_image_alt"])}">',
        '<meta name="twitter:card" content="summary_large_image">',
        '<script type="application/ld+json">',
        json.dumps(json_ld, ensure_ascii=False, indent=2),
        "</script>",
    ])

    def ul(items: list[str]) -> str:
        return "<ul>\n" + "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in items) + "\n</ul>"

    shots = [
        ("swiping", page["shot_swiping_alt"]),
        ("themes", page["shot_themes_alt"]),
        ("dictionary", page["shot_dictionary_alt"]),
        ("privacy", page["shot_privacy_alt"]),
    ]
    if lang == "en":
        shots.insert(1, ("practice", page["shot_practice_alt"]))
    shot_buttons = "\n".join(
        f'  <button type="button" popovertarget="shot-{name}">'
        f'{render_themed_img(f"{media_dir}/{name}-light.webp", f"{media_dir}/{name}-dark.webp", alt, 600, 1304, lazy=True)}'
        f"</button>"
        for name, alt in shots
    )
    close_label = esc(common["close"])
    shot_viewers = "\n".join(
        f'<div class="viewer" id="shot-{name}" popover><button type="button" popovertarget="shot-{name}" '
        f'popovertargetaction="hide" aria-label="{close_label}">'
        f'{render_themed_img(f"{media_dir}/{name}-light.webp", f"{media_dir}/{name}-dark.webp", "", 600, 1304, lazy=True)}'
        f'<span aria-hidden="true">×</span></button></div>'
        for name, _ in shots
    )
    faq_html = "\n".join(
        f'<h3>{esc(item["q"])}</h3>\n<p>{localize_html_links(item["a_html"], lang)}</p>'
        for item in page["faq"]
    )
    body = "\n".join([
        '<h1 class="app"><img src="/cursive/media/icon.svg" alt="" width="76" height="76">Cursive Swipe</h1>',
        f'<p class="lead">{esc(page["lead"])}</p>',
        f'<p>{localize_html_links(page["intro_p1"], lang)}</p>',
        f'<p>{localize_html_links(page["intro_p2"], lang)}</p>',
        "",
        '<details class="section" id="how-to">',
        f'<summary><h2>{esc(page["howto_summary"])}</h2></summary>',
        '<div class="section-body">',
        f'<h3>{esc(page["howto_enable_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_enable_p"], lang)}</p>',
        f'<h3>{esc(page["howto_swipe_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_swipe_p"], lang)}</p>',
        f'<h3>{esc(page["howto_tune_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_tune_p"], lang)}</p>',
        f'<h3>{esc(page["howto_langs_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_langs_p"], lang)}</p>',
        f'<h3>{esc(page["howto_private_h3"])}</h3>',
        ul(page["howto_private_items"]),
        f'<h3>{esc(page["howto_menu_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_menu_p"], lang)}</p>',
        ul(page["howto_menu_items"]),
        f'<h3>{esc(page["howto_dict_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_dict_p"], lang)}</p>',
        ul(page["howto_dict_items"]),
        f'<h3>{esc(page["howto_width_h3"])}</h3>',
        ul(page["howto_width_items"]),
        f'<h3>{esc(page["howto_layouts_h3"])}</h3>',
        f'<p>{localize_html_links(page["howto_layouts_p"], lang)}</p>',
        "</div>",
        "</details>",
        "",
        '<details class="section" id="features">',
        f'<summary><h2>{esc(page["features_summary"])}</h2></summary>',
        '<div class="section-body">',
        ul(page["features_items"]),
        "</div>",
        "</details>",
        "",
        '<details class="section" id="screenshots">',
        f'<summary><h2>{esc(page["screenshots_summary"])}</h2></summary>',
        '<div class="section-body">',
        '<div class="shots">',
        shot_buttons,
        "</div>",
        "</div>",
        "</details>",
        shot_viewers,
        "",
        '<details class="section" id="faq">',
        f'<summary><h2>{esc(page["faq_summary"])}</h2></summary>',
        '<div class="section-body">',
        faq_html,
        "</div>",
        "</details>",
        "",
        f'<p><a href="https://apps.apple.com/app/cursive-swipe/id6834829912">{esc(common["app_store"])}</a> · '
        f'<a href="https://github.com/accent-research/cursive">{esc(common["source_github"])}</a> · '
        f'<a href="{page_path(lang, "cursive/details/")}">{esc(common["technical_details"])}</a> · '
        f'<a href="{page_path(lang, "cursive/privacy/")}">{esc(common["privacy_policy"])}</a> · '
        f'<a href="{page_path(lang, "support/")}">{esc(common["support"])}</a></p>',
    ])
    return render_page(
        lang, "cursive/", page["title"], page["description"],
        render_header(lang, data, "cursive/"), body, data["footer"], extra_head,
    )


def build_details(lang: str, data: dict) -> str:
    page = data["details"]
    common = data["common"]
    url = page_url(lang, "cursive/details/")
    extra_head = "\n".join([
        '<meta name="apple-itunes-app" content="app-id=6834829912">',
        '<meta property="og:type" content="website">',
        '<meta property="og:site_name" content="Accent Research">',
        f'<meta property="og:title" content="{esc(page["title"])}">',
        f'<meta property="og:description" content="{esc(page["og_description"])}">',
        f'<meta property="og:url" content="{url}">',
    ])
    how_list = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["how_items"])
    bench_list = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["bench_items"])
    table_rows = "\n".join(
        f'    <tr>\n      <td><strong>{esc(r[0])}</strong><br><span class="muted">{esc(r[1])}</span></td>\n'
        f'      <td class="num">{esc(r[2])}</td>\n      <td class="num">{esc(r[3])}</td>\n    </tr>'
        for r in page["rows"]
    )
    close_label = esc(common["close"])
    body = "\n".join([
        f'<h1>{esc(page["h1"])}</h1>',
        f'<p class="lead">{esc(page["lead"])}</p>',
        "",
        '<details class="section" id="how-it-works">',
        f'<summary><h2>{esc(page["how_summary"])}</h2></summary>',
        '<div class="section-body">',
        f'<p>{esc(page["how_p"])}</p>',
        "<ul>",
        how_list,
        "</ul>",
        '<div class="diagram">',
        '  <button type="button" popovertarget="diagram-processing-chain">'
        + render_themed_img(
            "/cursive/media/processing-chain.svg",
            "/cursive/media/processing-chain-dark.svg",
            page["diagram_alt"],
            1400,
            802,
            lazy=True,
        )
        + "</button>",
        "</div>",
        "</div>",
        "</details>",
        f'<div class="viewer" id="diagram-processing-chain" popover><button type="button" '
        f'popovertarget="diagram-processing-chain" popovertargetaction="hide" aria-label="{close_label}">'
        + render_themed_img(
            "/cursive/media/processing-chain.svg",
            "/cursive/media/processing-chain-dark.svg",
            "",
            1400,
            802,
            extra_class="wide",
            lazy=True,
        )
        + '<span aria-hidden="true">×</span></button></div>',
        "",
        '<details class="section" id="benchmarks">',
        f'<summary><h2>{esc(page["bench_summary"])}</h2></summary>',
        '<div class="section-body">',
        f'<p>{localize_html_links(page["bench_p1"], lang)}</p>',
        "<ul>",
        bench_list,
        "</ul>",
        f'<p>{localize_html_links(page["bench_p2"], lang)}</p>',
        "</div>",
        "</details>",
        "",
        '<details class="section" id="app-size">',
        f'<summary><h2>{esc(page["size_summary"])}</h2></summary>',
        '<div class="section-body">',
        f'<p>{localize_html_links(page["size_p1"], lang)}</p>',
        "<table>",
        "  <thead>",
        "    <tr>",
        f'      <th scope="col">{esc(page["th_component"])}</th>',
        f'      <th class="num" scope="col">{esc(page["th_installed"])}</th>',
        f'      <th class="num" scope="col">{esc(page["th_download"])}</th>',
        "    </tr>",
        "  </thead>",
        "  <tbody>",
        table_rows,
        '    <tr class="total">',
        f'      <td>{esc(page["total_label"])}</td>',
        f'      <td class="num">{esc(page["total_installed"])}</td>',
        f'      <td class="num">{esc(page["total_download"])}</td>',
        "    </tr>",
        "  </tbody>",
        "</table>",
        f'<p>{esc(page["size_p2"])}</p>',
        "</div>",
        "</details>",
        "",
        f'<p><a href="{page_path(lang, "cursive/")}">{esc(common["about_cursive"])}</a> · '
        f'<a href="https://apps.apple.com/app/cursive-swipe/id6834829912">{esc(common["app_store"])}</a> · '
        f'<a href="https://github.com/accent-research/cursive">{esc(common["source_github"])}</a> · '
        f'<a href="{page_path(lang, "cursive/privacy/")}">{esc(common["privacy_policy"])}</a> · '
        f'<a href="{page_path(lang, "support/")}">{esc(common["support"])}</a></p>',
    ])
    return render_page(
        lang, "cursive/details/", page["title"], page["description"],
        render_header(lang, data, "cursive/details/"), body, data["footer"], extra_head,
    )


def build_cursive_privacy(lang: str, data: dict) -> str:
    page = data["cursive_privacy"]
    stays = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["stays_items"])
    body = "\n".join([
        f'<h1>{esc(page["h1"])}</h1>',
        f'<p class="muted">{esc(page["updated"])}</p>',
        "",
        f'<p class="lead">{localize_html_links(page["lead"], lang)}</p>',
        "",
        f'<h2>{esc(page["net_h2"])}</h2>',
        f'<p>{localize_html_links(page["net_p1"], lang)}</p>',
        f'<p>{esc(page["net_p2"])}</p>',
        "",
        f'<h2>{esc(page["stays_h2"])}</h2>',
        "<ul>",
        stays,
        "</ul>",
        f'<p>{localize_html_links(page["stays_p1"], lang)}</p>',
        f'<p>{localize_html_links(page["stays_p2"], lang)}</p>',
        "",
        f'<h2>{esc(page["backups_h2"])}</h2>',
        f'<p>{localize_html_links(page["backups_p"], lang)}</p>',
        "",
        f'<h2>{esc(page["control_h2"])}</h2>',
        f'<p>{esc(page["control_p"])}</p>',
        "",
        f'<h2>{esc(page["children_h2"])}</h2>',
        f'<p>{esc(page["children_p"])}</p>',
        "",
        f'<h2>{esc(page["changes_h2"])}</h2>',
        f'<p>{esc(page["changes_p"])}</p>',
        "",
        f'<h2>{esc(page["contact_h2"])}</h2>',
        '<p><a href="mailto:privacy@accentresearch.dev">privacy@accentresearch.dev</a></p>',
    ])
    return render_page(
        lang, "cursive/privacy/", page["title"], page["description"],
        render_header(lang, data, "cursive/privacy/"), body, data["footer"],
    )


def build_support(lang: str, data: dict) -> str:
    page = data["support"]
    common = data["common"]
    steps = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["setup_steps"])
    body = "\n".join([
        f'<h1>{esc(page["h1"])}</h1>',
        f'<p>{localize_html_links(page["intro"], lang)}</p>',
        "",
        f'<h2>{esc(page["setup_h2"])}</h2>',
        "<ol>",
        steps,
        "</ol>",
        f'<p>{esc(page["setup_p"])}</p>',
        "",
        f'<h2>{esc(page["faq_h2"])}</h2>',
        f'<p>{localize_html_links(page["q1"], lang)}</p>',
        f'<p>{localize_html_links(page["q2"], lang)}</p>',
        "",
        f'<p><a href="{page_path(lang, "cursive/")}">{esc(common["about_cursive"])}</a> · '
        f'<a href="{page_path(lang, "cursive/")}#how-to">{esc(common["how_to"])}</a> · '
        f'<a href="{page_path(lang, "cursive/details/")}">{esc(common["technical_details"])}</a> · '
        f'<a href="https://github.com/accent-research/cursive">{esc(common["source_github"])}</a> · '
        f'<a href="{page_path(lang, "cursive/privacy/")}">{esc(common["cursive_privacy_policy"])}</a></p>',
    ])
    return render_page(
        lang, "support/", page["title"], page["description"],
        render_header(lang, data, "support/"), body, data["footer"],
    )


def build_hydroponics(lang: str, data: dict) -> str:
    page = data["hydroponics"]
    does = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["does_items"])
    built = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["built_items"])
    body = "\n".join([
        f'<h1>{esc(page["h1"])}</h1>',
        f'<p class="lead">{esc(page["lead"])}</p>',
        f'<p>{esc(page["p1"])}</p>',
        f'<p class="status">{esc(page["status"])}</p>',
        "",
        f'<h2>{esc(page["does_h2"])}</h2>',
        "<ul>",
        does,
        "</ul>",
        "",
        f'<h2>{esc(page["built_h2"])}</h2>',
        "<ul>",
        built,
        "</ul>",
    ])
    return render_page(
        lang, "hydroponics/", page["title"], page["description"],
        render_header(lang, data, "hydroponics/"), body, data["footer"],
    )


def build_privacy(lang: str, data: dict) -> str:
    page = data["privacy"]
    items = "\n".join(f"  <li>{localize_html_links(item, lang)}</li>" for item in page["site_items"])
    body = "\n".join([
        f'<h1>{esc(page["h1"])}</h1>',
        f'<p>{localize_html_links(page["apps_p"], lang)}</p>',
        "",
        f'<h2>{esc(page["site_h2"])}</h2>',
        f'<p>{esc(page["site_p1"])}</p>',
        f'<p>{esc(page["site_p2"])}</p>',
        "<ul>",
        items,
        "</ul>",
        "",
        f'<h2>{esc(page["email_h2"])}</h2>',
        f'<p>{esc(page["email_p"])}</p>',
        "",
        f'<h2>{esc(page["contact_h2"])}</h2>',
        '<p><a href="mailto:privacy@accentresearch.dev">privacy@accentresearch.dev</a></p>',
    ])
    return render_page(
        lang, "privacy/", page["title"], page["description"],
        render_header(lang, data, "privacy/"), body, data["footer"],
    )


def build_404(en_data: dict) -> str:
    header = render_header("en", en_data, "", link_to_home=True)
    return (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        "<title>Not found — Accent Research</title>\n"
        '<meta name="description" content="Page not found.">\n'
        '<meta name="robots" content="noindex">\n'
        '<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">\n'
        '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
        '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        '<link rel="stylesheet" href="/style.css">\n'
        "</head>\n"
        "<body>\n"
        f"{header}\n"
        "<main>\n"
        "<h1>Page not found</h1>\n"
        '<p><a href="/">Back to the home page</a></p>\n'
        "</main>\n"
        "<footer>\n"
        f'  <p>{esc(en_data["footer"])}</p>\n'
        "</footer>\n"
        "</body>\n"
        "</html>\n"
    )


def build_sitemap() -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"',
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]
    for _, rel_dir, lastmod in PAGES:
        for lang, _, _ in LOCALES:
            loc = page_url(lang, rel_dir)
            lines.append("  <url>")
            lines.append(f"    <loc>{loc}</loc>")
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{page_url("en", rel_dir)}"/>')
            for alt_code, _, _ in LOCALES:
                lines.append(
                    f'    <xhtml:link rel="alternate" hreflang="{alt_code}" href="{page_url(alt_code, rel_dir)}"/>'
                )
            lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


BUILDERS = {
    "home": build_home,
    "cursive": build_cursive,
    "details": build_details,
    "cursive_privacy": build_cursive_privacy,
    "support": build_support,
    "hydroponics": build_hydroponics,
    "privacy": build_privacy,
}


def main() -> int:
    loaded: dict[str, dict] = {}
    for code, _, _ in LOCALES:
        path = I18N_DIR / f"{code}.json"
        if not path.is_file():
            raise SystemExit(f"missing translation file: {path}")
        loaded[code] = json.loads(path.read_text(encoding="utf-8"))

    written = 0
    for code, _, _ in LOCALES:
        data = loaded[code]
        for key, rel_dir, _ in PAGES:
            out_dir = PUBLIC / page_path(code, rel_dir).strip("/")
            out_file = out_dir / "index.html" if page_path(code, rel_dir) != "/" else PUBLIC / "index.html"
            out_file.parent.mkdir(parents=True, exist_ok=True)
            out_file.write_text(BUILDERS[key](code, data), encoding="utf-8")
            written += 1

    (PUBLIC / "404.html").write_text(build_404(loaded["en"]), encoding="utf-8")
    (PUBLIC / "sitemap.xml").write_text(build_sitemap(), encoding="utf-8")
    print(f"Generated {written} localized pages + 404.html + sitemap.xml ({len(LOCALES)} locales).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
