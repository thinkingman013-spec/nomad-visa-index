#!/usr/bin/env python3
"""Generate the Nomad Visa Index static site from committed JSON data."""

from __future__ import annotations

import html
import json
import re
import shutil
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SITE_URL = "https://thinkingman013-spec.github.io/nomad-visa-index"
SITE_NAME = "Nomad Visa Index"
NOT_STATED = "not officially stated"
EXCLUDED_COUNTRIES = {"Anguilla"}
BARBADOS_NOTE = "status under review after 31 Dec 2026"

MONTHS = {
    1: "Jan",
    2: "Feb",
    3: "Mar",
    4: "Apr",
    5: "May",
    6: "Jun",
    7: "Jul",
    8: "Aug",
    9: "Sep",
    10: "Oct",
    11: "Nov",
    12: "Dec",
}


def e(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def load_json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def slugify(name: str) -> str:
    text = name.lower().replace("ç", "c").replace("ü", "u").replace("ö", "o")
    text = text.replace("á", "a").replace("é", "e").replace("í", "i").replace("ó", "o")
    text = text.replace("ú", "u").replace("ñ", "n")
    text = re.sub(r"[^a-z0-9]+", "-", text).strip("-")
    return text


def format_date(value) -> str:
    if not value:
        return NOT_STATED
    text = str(value)
    try:
        parsed = datetime.strptime(text[:10], "%Y-%m-%d").date()
        return f"{parsed.day} {MONTHS[parsed.month]} {parsed.year}"
    except ValueError:
        return text


def format_usd(value) -> str:
    if value is None or value == "":
        return NOT_STATED
    number = float(value)
    if number.is_integer():
        return f"${int(number):,}"
    return f"${number:,.2f}"


def format_months(value) -> str:
    if value is None or value == "":
        return NOT_STATED
    number = float(value)
    label = str(int(number)) if number.is_integer() else str(number)
    unit = "month" if number == 1 else "months"
    return f"{label} {unit}"


def blank(value) -> bool:
    return value is None or str(value).strip() == ""


def display(value) -> str:
    return NOT_STATED if blank(value) else str(value)


def split_urls(value) -> list[str]:
    if blank(value):
        return []
    parts = re.split(r"\s*;\s*", str(value).strip())
    return [part for part in parts if part]


def source_links(row: dict) -> str:
    official = split_urls(row.get("official_source_url"))
    secondary = split_urls(row.get("secondary_source_url"))
    bits = []
    if official:
        links = ", ".join(
            f'<a href="{e(url)}" rel="noopener noreferrer">official source</a>'
            if i == 0
            else f'<a href="{e(url)}" rel="noopener noreferrer">official source {i + 1}</a>'
            for i, url in enumerate(official)
        )
        bits.append(links)
    else:
        bits.append("official source not read")
    if secondary:
        links = ", ".join(
            f'<a href="{e(url)}" rel="noopener noreferrer">secondary source</a>'
            if i == 0
            else f'<a href="{e(url)}" rel="noopener noreferrer">secondary source {i + 1}</a>'
            for i, url in enumerate(secondary)
        )
        bits.append(links)
    return "; ".join(bits)


def provenance(row: dict) -> str:
    checked = format_date(row.get("last_verified"))
    confidence = display(row.get("confidence"))
    return (
        f'<span class="prov">{source_links(row)}'
        f" · last checked {e(checked)}"
        f" · confidence {e(confidence)}</span>"
    )


def confidence_badge(level: str | None) -> str:
    label = display(level)
    css = label if label in {"high", "medium", "low"} else ""
    return f'<span class="badge {e(css)}">{e(label)}</span>'


def renewable_flag(value) -> str:
    if blank(value):
        return ""
    text = str(value).strip().lower()
    if text.startswith("y"):
        return "yes"
    if text.startswith("n"):
        return "no"
    return "other"


def program_bucket(row: dict) -> str:
    status = (row.get("status") or "").strip().lower()
    name = (row.get("visa_name") or "").lower()
    notes = (row.get("notes") or "").lower()
    if status == "closed":
        return "closed"
    if status == "paused" and ("announced" in name or notes.startswith("announced")):
        return "announced"
    if status == "paused":
        return "paused"
    if status == "active":
        return "active"
    return status


def is_published_country(row: dict) -> bool:
    if row.get("country") in EXCLUDED_COUNTRIES:
        return False
    if row.get("status") == "visitor promotion":
        return False
    return True


def rel_prefix(depth: int) -> str:
    return "../" * depth


def page_url(path: str) -> str:
    if path == "index.html":
        return SITE_URL + "/"
    if path.endswith("/index.html"):
        return SITE_URL + "/" + path[: -len("index.html")]
    return SITE_URL + "/" + path


def json_ld(data: dict) -> str:
    return (
        '<script type="application/ld+json">'
        + json.dumps(data, ensure_ascii=False)
        + "</script>"
    )


def layout(
    *,
    title: str,
    description: str,
    path: str,
    depth: int,
    body: str,
    crumbs: list[tuple[str, str]] | None = None,
    extra_head: str = "",
) -> str:
    prefix = rel_prefix(depth)
    canonical = page_url(path)
    crumb_html = ""
    if crumbs:
        items = []
        for label, href in crumbs:
            if href:
                items.append(f'<a href="{e(prefix + href)}">{e(label)}</a>')
            else:
                items.append(e(label))
        crumb_html = '<p class="crumb">' + " / ".join(items) + "</p>"
    nav = [
        ("Compare", "index.html"),
        ("Full list", "countries-with-digital-nomad-visas/index.html"),
        ("Changes", "changes/index.html"),
        ("About", "about/index.html"),
    ]
    nav_html = "".join(
        f'<a href="{e(prefix + href)}">{e(label)}</a>' for label, href in nav
    )
    footer_links = [
        ("Cheapest", "cheapest-digital-nomad-visas/index.html"),
        ("Easiest", "easiest-digital-nomad-visas/index.html"),
        ("Income", "income-requirements/index.html"),
        ("Europe", "digital-nomad-visa-europe/index.html"),
        ("Disclaimer", "disclaimer/index.html"),
    ]
    footer_html = "".join(
        f'<a href="{e(prefix + href)}">{e(label)}</a>' for label, href in footer_links
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(SITE_NAME)}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(description)}">
<link rel="stylesheet" href="{e(prefix)}assets/style.css">
{extra_head}
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="site-header">
  <div class="wrap header-inner">
    <a class="brand" href="{e(prefix)}index.html">{e(SITE_NAME)}</a>
    <nav class="nav" aria-label="Primary">{nav_html}</nav>
  </div>
</header>
<main id="content" class="wrap">
{crumb_html}
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <nav aria-label="Footer">{footer_html}</nav>
    <p>{e(SITE_NAME)} compares published digital nomad visa rules. It is not legal, tax, or immigration advice. Figures stay blank when an official source does not state them.</p>
  </div>
</footer>
</body>
</html>
"""


def write_page(path: str, content: str) -> None:
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def figure_block(label: str, value_html: str, row: dict) -> str:
    return (
        f'<article class="figure"><h3>{e(label)}</h3>'
        f'<div class="value">{value_html}</div>{provenance(row)}</article>'
    )


def country_href(row: dict, depth: int) -> str:
    return f'{rel_prefix(depth)}countries/{slugify(row["country"])}/index.html'


def income_cell(row: dict) -> str:
    usd = format_usd(row.get("min_income_monthly_usd"))
    original = row.get("income_original")
    extra = ""
    if not blank(original):
        extra = f'<div class="muted">{e(original)}</div>'
    elif blank(row.get("min_income_monthly_usd")):
        extra = ""
    return f"{e(usd)}{extra}{provenance(row)}"


def simple_cell(value_html: str, row: dict) -> str:
    return f"{value_html}{provenance(row)}"


def active_rows(visas: list[dict]) -> list[dict]:
    rows = [
        row
        for row in visas
        if row.get("status") == "active" and row.get("country") not in EXCLUDED_COUNTRIES
    ]
    rows.sort(key=lambda row: row["country"])
    return rows


def other_rows(visas: list[dict]) -> dict[str, list[dict]]:
    groups = {"closed": [], "paused": [], "announced": []}
    for row in visas:
        if not is_published_country(row):
            continue
        bucket = program_bucket(row)
        if bucket in groups:
            groups[bucket].append(row)
    for key in groups:
        groups[key].sort(key=lambda row: row["country"])
    return groups


def row_attrs(row: dict) -> str:
    income = row.get("min_income_monthly_usd")
    fee = row.get("application_fee_usd")
    duration = row.get("initial_length_months")
    search = " ".join(
        str(row.get(key) or "")
        for key in ("country", "visa_name", "region", "tax_treatment", "family_income_rules")
    )
    return (
        f'data-country="{e(row["country"])}" '
        f'data-region="{e(row.get("region") or "")}" '
        f'data-income="{e("" if income is None else income)}" '
        f'data-fee="{e("" if fee is None else fee)}" '
        f'data-duration="{e("" if duration is None else duration)}" '
        f'data-renewable="{e(renewable_flag(row.get("renewable")))}" '
        f'data-confidence="{e(row.get("confidence") or "")}" '
        f'data-search="{e(search)}"'
    )


def barbados_note(row: dict) -> str:
    if row.get("country") == "Barbados":
        return f' <span class="badge review">{e(BARBADOS_NOTE)}</span>'
    return ""


def compare_table(rows: list[dict], depth: int) -> str:
    body = []
    for row in rows:
        href = country_href(row, depth)
        body.append(
            "<tr {attrs}>"
            '<td><a href="{href}">{country}</a>{note}<div class="muted">{visa}</div></td>'
            "<td>{region}</td>"
            "<td>{income}</td>"
            "<td>{fee}</td>"
            "<td>{duration}</td>"
            "<td>{renewable}</td>"
            "<td>{family}</td>"
            "<td>{tax}</td>"
            "</tr>".format(
                attrs=row_attrs(row),
                href=e(href),
                country=e(row["country"]),
                note=barbados_note(row),
                visa=e(row.get("visa_name") or ""),
                region=simple_cell(e(display(row.get("region"))), row),
                income=income_cell(row),
                fee=simple_cell(e(format_usd(row.get("application_fee_usd"))), row),
                duration=simple_cell(e(format_months(row.get("initial_length_months"))), row),
                renewable=simple_cell(e(display(row.get("renewable"))), row),
                family=simple_cell(e(display(row.get("family_income_rules"))), row),
                tax=simple_cell(e(display(row.get("tax_treatment"))), row),
            )
        )
    headers = [
        ("country", "Country"),
        ("region", "Region"),
        ("income", "Income requirement (USD)"),
        ("fee", "Fee"),
        ("duration", "Duration"),
        ("renewable", "Renewable"),
        ("family", "Family"),
        ("tax", "Tax notes"),
    ]
    head = "".join(
        f'<th scope="col" data-sort="{key}" aria-sort="none"><button type="button">{label}</button></th>'
        for key, label in headers
    )
    return (
        '<div class="table-scroll compare-table">'
        "<table data-compare-table>"
        "<caption>Active digital nomad visas</caption>"
        f"<thead><tr>{head}</tr></thead>"
        f"<tbody>{''.join(body)}</tbody>"
        "</table></div>"
    )


def compare_cards(rows: list[dict], depth: int) -> str:
    cards = []
    for row in rows:
        href = country_href(row, depth)
        cards.append(
            f'<article class="card" data-compare-card {row_attrs(row)}>'
            f'<h3><a href="{e(href)}">{e(row["country"])}</a>{barbados_note(row)}</h3>'
            f'<p class="muted">{e(row.get("visa_name") or "")}</p>'
            f"<p><strong>Region:</strong> {e(display(row.get('region')))}{provenance(row)}</p>"
            f"<p><strong>Income requirement (USD):</strong> {e(format_usd(row.get('min_income_monthly_usd')))}"
            f"{'' if blank(row.get('income_original')) else '<br>' + e(row.get('income_original'))}{provenance(row)}</p>"
            f"<p><strong>Fee:</strong> {e(format_usd(row.get('application_fee_usd')))}{provenance(row)}</p>"
            f"<p><strong>Duration:</strong> {e(format_months(row.get('initial_length_months')))}{provenance(row)}</p>"
            f"<p><strong>Renewable:</strong> {e(display(row.get('renewable')))}{provenance(row)}</p>"
            f"<p><strong>Family:</strong> {e(display(row.get('family_income_rules')))}{provenance(row)}</p>"
            f"<p><strong>Tax notes:</strong> {e(display(row.get('tax_treatment')))}{provenance(row)}</p>"
            "</article>"
        )
    return f'<div class="cards compare-cards" data-compare-cards>{"".join(cards)}</div>'


def other_section(groups: dict[str, list[dict]], depth: int) -> str:
    blocks = []
    labels = {
        "closed": "Closed programs",
        "paused": "Paused programs",
        "announced": "Announced programs",
    }
    for key in ("closed", "paused", "announced"):
        items = groups[key]
        if not items:
            continue
        lis = []
        for row in items:
            href = country_href(row, depth)
            lis.append(
                "<li>"
                f'<a href="{e(href)}">{e(row["country"])}</a>'
                f' — {e(row.get("visa_name") or NOT_STATED)} '
                f'<span class="badge {e(key)}">{e(key)}</span>'
                f"{provenance(row)}"
                f'<div class="muted">{e(display(row.get("notes")))}</div>'
                "</li>"
            )
        blocks.append(f"<h3>{labels[key]}</h3><ul class=\"list-plain\">{''.join(lis)}</ul>")
    return (
        "<section id=\"not-open\">"
        "<h2>Closed, paused, and announced programs</h2>"
        "<p>These programs are not counted as active visas. Status comes from the master sheet. "
        "Announced programs are listed separately when the sheet records them as announced and not yet open.</p>"
        + "".join(blocks)
        + "</section>"
    )


def build_home(active: list[dict], groups: dict[str, list[dict]], checked: str) -> str:
    regions = sorted({row.get("region") for row in active if row.get("region")})
    region_options = "".join(f'<option value="{e(region)}">{e(region)}</option>' for region in regions)
    high = sum(1 for row in active if row.get("confidence") == "high")
    body = f"""
<section class="hero">
  <h1>Digital nomad visas, compared from official sources</h1>
  <p class="lede">A faceless index of published visa rules: income, fees, length of stay, renewals, family rules, and tax notes. Blank cells mean the figure is not officially stated.</p>
  <div class="stats">
    <div class="stat"><strong data-active-count="{len(active)}">{len(active)}</strong> active visas shown</div>
    <div class="stat"><strong>{high}</strong> high-confidence rows</div>
    <div class="stat"><strong>{len(groups['closed']) + len(groups['paused']) + len(groups['announced'])}</strong> closed, paused, or announced</div>
    <div class="stat"><strong>{e(checked)}</strong> latest check date in the data</div>
  </div>
</section>
<section>
  <h2>Comparison table</h2>
  <p>Showing <span data-visible-count>{len(active)}</span> of {len(active)} active programs. Sort a column, or filter by region, renewal, and confidence. Each figure carries its source link, last-checked date, and confidence level.</p>
  <form class="filters" action="#content" method="get">
    <label>Search<input id="filter-search" type="search" name="q" placeholder="Country, visa, or tax note"></label>
    <label>Region<select id="filter-region" name="region"><option value="">All regions</option>{region_options}</select></label>
    <label>Renewable<select id="filter-renewable" name="renewable"><option value="">Any</option><option value="yes">Yes</option><option value="no">No</option><option value="other">Other wording</option></select></label>
    <label>Confidence<select id="filter-confidence" name="confidence"><option value="">Any</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></label>
    <button class="secondary" id="filter-reset" type="button">Reset</button>
  </form>
  {compare_table(active, 0)}
  {compare_cards(active, 0)}
</section>
{other_section(groups, 0)}
<aside class="slot" data-affiliate-slot="empty">
  <strong>Affiliate slot:</strong> empty. No affiliate links are published on this site yet.
</aside>
<p class="muted">Visitor promotions and one unconfirmed closure are excluded from every count and table. See the <a href="about/index.html">methodology</a>.</p>
<script src="assets/site.js" defer></script>
"""
    # Fix the renewable filter: an empty option value of "" is already used by "Any".
    # The extra empty option is a mistake; rebuild that select cleanly below if needed.
    extra = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": SITE_NAME,
            "url": SITE_URL + "/",
            "description": "Comparison of digital nomad visas using published official sources.",
            "inLanguage": "en",
        }
    ) + json_ld(
        {
            "@context": "https://schema.org",
            "@type": "ItemList",
            "name": "Active digital nomad visas",
            "numberOfItems": len(active),
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": i,
                    "name": row["country"],
                    "url": page_url(f"countries/{slugify(row['country'])}/index.html"),
                }
                for i, row in enumerate(active, 1)
            ],
        }
    )
    return layout(
        title="Nomad Visa Index: digital nomad visas compared",
        description=f"Compare {len(active)} active digital nomad visas by income requirement, fee, duration, renewal, family rules, tax notes, and region. Official sources, last-checked dates, and confidence levels.",
        path="index.html",
        depth=0,
        body=body,
        extra_head=extra,
    )


def build_country(row: dict) -> str:
    bucket = program_bucket(row)
    status_label = bucket if bucket != "active" else "active"
    fields = [
        ("Status", e(display(row.get("status")))),
        ("Region", e(display(row.get("region")))),
        ("Visa or program", e(display(row.get("visa_name")))),
        ("Income requirement in USD per month", e(format_usd(row.get("min_income_monthly_usd")))),
        ("Income rule as stated", e(display(row.get("income_original")))),
        ("Family income rules", e(display(row.get("family_income_rules")))),
        ("Application fee in USD", e(format_usd(row.get("application_fee_usd")))),
        ("Initial length", e(format_months(row.get("initial_length_months")))),
        ("Renewable", e(display(row.get("renewable")))),
        ("Path to residency", e(display(row.get("path_to_residency")))),
        ("Tax notes", e(display(row.get("tax_treatment")))),
        ("Health insurance required", e(display(row.get("health_insurance_required")))),
        ("Processing time", e(display(row.get("processing_time")))),
        ("Apply online", e(display(row.get("apply_online")))),
    ]
    figures = "".join(figure_block(label, value, row) for label, value in fields)
    review = ""
    if row.get("country") == "Barbados":
        review = f'<p class="note"><strong>{e(BARBADOS_NOTE)}.</strong> The master sheet keeps this program active as of 31 Dec 2026 and records that no official extension into 2027 was found.</p>'
    notes = ""
    if not blank(row.get("notes")):
        notes = f'<section><h2>Verification notes</h2><p>{e(row["notes"])}</p>{provenance(row)}</section>'
    body = f"""
<article class="page-head">
  <h1>{e(row["country"])} digital nomad visa</h1>
  <p class="lede">{e(display(row.get("visa_name")))}</p>
  <p><span class="badge {e(status_label)}">{e(status_label)}</span> {confidence_badge(row.get("confidence"))}{barbados_note(row)}</p>
  {review}
</article>
<section>
  <h2>Published figures</h2>
  <div class="figure-grid">{figures}</div>
</section>
{notes}
<aside class="slot" data-affiliate-slot="empty">
  <strong>Affiliate slot:</strong> empty. No affiliate links are published on this site yet.
</aside>
<p><a href="../../index.html">Back to the comparison table</a></p>
"""
    extra = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "WebPage",
            "name": f'{row["country"]} digital nomad visa',
            "url": page_url(f'countries/{slugify(row["country"])}/index.html'),
            "isPartOf": {"@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/"},
            "about": row.get("visa_name"),
            "inLanguage": "en",
        }
    )
    income = format_usd(row.get("min_income_monthly_usd"))
    return layout(
        title=f'{row["country"]} digital nomad visa: income, fee, and rules | {SITE_NAME}',
        description=f'{row["country"]} {display(row.get("visa_name"))}. Income requirement: {income}. Fee: {format_usd(row.get("application_fee_usd"))}. Last checked {format_date(row.get("last_verified"))}. Confidence: {display(row.get("confidence"))}.',
        path=f'countries/{slugify(row["country"])}/index.html',
        depth=2,
        body=body,
        crumbs=[("Home", "index.html"), (row["country"], "")],
        extra_head=extra,
    )


def change_sort_key(row: dict):
    text = str(row.get("date") or "")
    match = re.match(r"(\d{4})-(\d{2})-(\d{2})", text)
    if match:
        return (0, -int(match.group(1)), -int(match.group(2)), -int(match.group(3)), text)
    match = re.match(r"(\d{4})-(\d{2})", text)
    if match:
        return (1, -int(match.group(1)), -int(match.group(2)), 0, text)
    match = re.match(r"(\d{4})", text)
    if match:
        return (2, -int(match.group(1)), 0, 0, text)
    return (3, 0, 0, 0, text)


def build_changes(changes: list[dict]) -> str:
    rows = sorted(changes, key=change_sort_key)
    items = []
    for row in rows:
        urls = split_urls(row.get("source_url"))
        source = (
            ", ".join(
                f'<a href="{e(url)}" rel="noopener noreferrer">source</a>' for url in urls
            )
            if urls
            else "source not stated"
        )
        items.append(
            "<article class=\"card\">"
            f"<h3>{e(display(row.get('country')))}: {e(display(row.get('change_type')))}</h3>"
            f"<p>{e(display(row.get('what_changed')))}</p>"
            f"<p class=\"prov\">{e(display(row.get('date')))} · {source} · confidence {e(display(row.get('confidence')))}</p>"
            "</article>"
        )
    body = f"""
<section class="page-head">
  <h1>Recent changes to digital nomad visas</h1>
  <p class="lede">Openings, closures, threshold changes, and verification updates recorded in the changes sheet. Dates are kept as recorded, including partial dates.</p>
</section>
<div class="cards">{''.join(items)}</div>
"""
    extra = json_ld(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "Recent digital nomad visa changes",
            "url": page_url("changes/index.html"),
            "inLanguage": "en",
        }
    )
    return layout(
        title=f"Recent digital nomad visa changes | {SITE_NAME}",
        description="A dated log of digital nomad visa openings, closures, threshold changes, and verification updates, with source links and confidence levels.",
        path="changes/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Recent changes", "")],
        extra_head=extra,
    )


def program_list(rows: list[dict], depth: int) -> str:
    items = []
    for row in rows:
        items.append(
            "<li>"
            f'<a href="{e(country_href(row, depth))}">{e(row["country"])}</a>'
            f' — {e(display(row.get("visa_name")))}'
            f"{barbados_note(row)}"
            f"{provenance(row)}"
            "</li>"
        )
    return f'<ol class="list-plain">{"".join(items)}</ol>'


def build_full_list(active: list[dict]) -> str:
    body = f"""
<section class="page-head">
  <h1>Countries with digital nomad visas</h1>
  <p class="lede">This is the full list of programs counted as active on this site: {len(active)} countries or territories. The list is generated from the master sheet.</p>
</section>
<section class="note">
  <h2>Methodology</h2>
  <p>A row is included only when its status is active. Visitor promotions are excluded because they are not dedicated nomad visas. Anguilla is excluded for now because a reported closure is unconfirmed. Closed, paused, and announced programs are listed on the home page and are not part of this count.</p>
</section>
{program_list(active, 1)}
"""
    return layout(
        title=f"Countries with digital nomad visas: full list | {SITE_NAME}",
        description=f"Full list of {len(active)} countries and territories with an active digital nomad visa or remote-work status in the Nomad Visa Index.",
        path="countries-with-digital-nomad-visas/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Full list", "")],
    )


def build_cheapest(active: list[dict]) -> str:
    priced = [row for row in active if row.get("application_fee_usd") is not None]
    unpriced = [row for row in active if row.get("application_fee_usd") is None]
    priced.sort(key=lambda row: (float(row["application_fee_usd"]), row["country"]))
    unpriced.sort(key=lambda row: row["country"])
    rows_html = []
    for row in priced:
        rows_html.append(
            "<tr>"
            f'<td><a href="{e(country_href(row, 1))}">{e(row["country"])}</a>{barbados_note(row)}</td>'
            f"<td>{simple_cell(e(format_usd(row.get('application_fee_usd'))), row)}</td>"
            f"<td>{e(display(row.get('visa_name')))}</td>"
            "</tr>"
        )
    missing = "".join(
        f'<li><a href="{e(country_href(row, 1))}">{e(row["country"])}</a>: fee {NOT_STATED}{provenance(row)}</li>'
        for row in unpriced
    )
    body = f"""
<section class="page-head">
  <h1>Cheapest digital nomad visas</h1>
  <p class="lede">Programs are ordered by the USD application fee recorded in the master sheet, lowest first. Only fees with a stated USD amount are ranked.</p>
</section>
<section class="note">
  <h2>Methodology</h2>
  <p>Cheapest means the lowest recorded government fee in USD, not the lowest cost of living, insurance, or travel. A fee of $0 is shown only when the sheet records zero. Some fees are consulate-specific or exclude later card charges; those limits are on the country page. Programs with no official USD fee are listed separately and are not ranked. No missing fee is estimated.</p>
</section>
<div class="table-scroll">
<table>
  <caption>Active programs with a stated USD fee</caption>
  <thead><tr><th scope="col">Country</th><th scope="col">Fee</th><th scope="col">Program</th></tr></thead>
  <tbody>{''.join(rows_html)}</tbody>
</table>
</div>
<h2>Fee not officially stated</h2>
<ul class="list-plain">{missing}</ul>
"""
    return layout(
        title=f"Cheapest digital nomad visas by stated fee | {SITE_NAME}",
        description="Digital nomad visas ranked only by a stated USD application fee. Programs without an official USD fee are listed separately and are not estimated.",
        path="cheapest-digital-nomad-visas/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Cheapest visas", "")],
    )


def online_yes(row: dict) -> bool:
    value = row.get("apply_online")
    return not blank(value) and str(value).strip().lower().startswith("y")


def no_income_floor(row: dict) -> bool:
    text = (row.get("income_original") or "").lower()
    markers = (
        "no income floor",
        "no fixed amount",
        "no minimum monthly income",
        "no income threshold",
    )
    return any(marker in text for marker in markers)


def build_easiest(active: list[dict]) -> str:
    online = [row for row in active if online_yes(row)]
    no_floor = [row for row in active if no_income_floor(row)]
    online.sort(key=lambda row: row["country"])
    no_floor.sort(key=lambda row: row["country"])
    body = f"""
<section class="page-head">
  <h1>Easiest digital nomad visas</h1>
  <p class="lede">No government publishes an official ease score. This page groups programs by two traits that the master sheet actually records.</p>
</section>
<section class="note">
  <h2>Methodology</h2>
  <p>This is not a ranking of approval odds, document burden, or nationality rules. A program appears under online application only when the sheet records that applications can be filed online. A program appears under no fixed income floor only when the stated income rule says there is no income floor, no fixed amount, or no minimum monthly income. Savings tests, wage formulas, and blank income fields are not treated as easy. Programs missing those fields are omitted from that group rather than guessed.</p>
</section>
<h2>Online application recorded</h2>
{program_list(online, 1)}
<h2>No fixed income floor stated</h2>
{program_list(no_floor, 1)}
"""
    return layout(
        title=f"Easiest digital nomad visas: published traits only | {SITE_NAME}",
        description="Digital nomad visas grouped by recorded online application and by a stated rule of no fixed income floor. This is not an official ease ranking.",
        path="easiest-digital-nomad-visas/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Easiest visas", "")],
    )


def build_income(active: list[dict]) -> str:
    stated = [row for row in active if row.get("min_income_monthly_usd") is not None]
    unstated = [row for row in active if row.get("min_income_monthly_usd") is None]
    stated.sort(key=lambda row: (float(row["min_income_monthly_usd"]), row["country"]))
    unstated.sort(key=lambda row: row["country"])
    rows_html = []
    for row in stated:
        rows_html.append(
            "<tr>"
            f'<td><a href="{e(country_href(row, 1))}">{e(row["country"])}</a>{barbados_note(row)}</td>'
            f"<td>{income_cell(row)}</td>"
            "</tr>"
        )
    missing = "".join(
        "<li>"
        f'<a href="{e(country_href(row, 1))}">{e(row["country"])}</a>: '
        f"USD monthly figure {NOT_STATED}. "
        f"Stated rule: {e(display(row.get('income_original')))}"
        f"{provenance(row)}</li>"
        for row in unstated
    )
    body = f"""
<section class="page-head">
  <h1>Digital nomad visa income requirements compared</h1>
  <p class="lede">Monthly USD income figures are shown only where the master sheet records a single official or converted amount. Other income rules stay in the original wording.</p>
</section>
<section class="note">
  <h2>Methodology</h2>
  <p>The USD column is taken from the master sheet. Euro amounts in that sheet use 1.07 USD per euro, as documented in the sheet notes. Annual amounts are already divided by 12 in the sheet. A blank USD figure is shown as not officially stated. That includes savings tests, age or region tiers, wage formulas with no confirmed current amount, and consulate-specific figures. Those programs are listed with the original stated rule and are not converted here.</p>
</section>
<div class="table-scroll">
<table>
  <caption>Active programs with a stated monthly USD income figure</caption>
  <thead><tr><th scope="col">Country</th><th scope="col">Income requirement</th></tr></thead>
  <tbody>{''.join(rows_html)}</tbody>
</table>
</div>
<h2>No single monthly USD figure</h2>
<ul class="list-plain">{missing}</ul>
"""
    return layout(
        title=f"Digital nomad visa income requirements compared | {SITE_NAME}",
        description="Compare stated monthly USD income requirements for digital nomad visas. Blank figures stay blank when no single official USD amount is recorded.",
        path="income-requirements/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Income requirements", "")],
    )


def build_europe(active: list[dict]) -> str:
    europe = [row for row in active if row.get("region") == "Europe"]
    europe.sort(key=lambda row: row["country"])
    body = f"""
<section class="page-head">
  <h1>Digital nomad visas in Europe</h1>
  <p class="lede">{len(europe)} active European programs from the master sheet. Türkiye is included because the sheet places it in Europe.</p>
</section>
<section class="note">
  <h2>Methodology</h2>
  <p>This page lists active rows whose region is Europe. It uses the same inclusion rules as the home table. Income, fee, and duration stay blank when the sheet leaves them blank. Closed European programs are not listed here.</p>
</section>
{compare_table(europe, 1)}
{compare_cards(europe, 1)}
<script src="../assets/site.js" defer></script>
"""
    # Europe page reuses the compare table, which expects filter controls.
    # Add the same filters so sorting still works, without implying a second dataset.
    filters = """
<form class="filters" action="#content" method="get">
  <label>Search<input id="filter-search" type="search" name="q" placeholder="Country or visa"></label>
  <label>Region<select id="filter-region" name="region"><option value="">All regions</option><option value="Europe">Europe</option></select></label>
  <label>Renewable<select id="filter-renewable" name="renewable"><option value="">Any</option><option value="yes">Yes</option><option value="no">No</option><option value="other">Other wording</option></select></label>
  <label>Confidence<select id="filter-confidence" name="confidence"><option value="">Any</option><option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option></select></label>
  <button class="secondary" id="filter-reset" type="button">Reset</button>
</form>
<p>Showing <span data-visible-count>""" + str(len(europe)) + """</span> European programs.</p>
"""
    body = body.replace("<h2>Methodology</h2>", "<h2>Methodology</h2>", 1)
    body = body.replace(compare_table(europe, 1), filters + compare_table(europe, 1), 1)
    return layout(
        title=f"Digital nomad visa Europe: {len(europe)} active programs | {SITE_NAME}",
        description=f"Compare {len(europe)} active digital nomad visas in Europe by income, fee, duration, renewal, family rules, and tax notes.",
        path="digital-nomad-visa-europe/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Europe", "")],
    )


def build_about(active_count: int) -> str:
    body = f"""
<section class="page-head">
  <h1>About and methodology</h1>
  <p class="lede">{e(SITE_NAME)} is a faceless English index of digital nomad visa rules. It compares published figures. It does not recommend a country or prepare an application.</p>
</section>
<section>
  <h2>What the index counts</h2>
  <p>The comparison table includes only rows marked active in the master sheet. That count is {active_count}. Visitor promotions are excluded from every count and table. Anguilla is excluded for now because its closure is unconfirmed. Closed, paused, and announced programs appear in a separate section.</p>
  <h2>Sources and blanks</h2>
  <p>Each figure shows the official source link when the sheet records one, the last-checked date, and the confidence level. If an official page could not be read, the page says so and may show the secondary source recorded in the sheet. A blank value is shown as not officially stated. Missing numbers are never filled in from memory or from an older unverified draft.</p>
  <h2>Confidence</h2>
  <p>High means an official page confirms the main requirement and status. Medium means the row is consistent with secondary sources that cite official sources, or an official page confirms only part of the rule. Low means the row is conflicting, unclear, or the official page could not be read.</p>
  <h2>Barbados</h2>
  <p>Barbados is shown as active with the note “{e(BARBADOS_NOTE)}”. The sheet records that official approval ran until 31 Dec 2026 and that no official extension was found.</p>
  <h2>Updates</h2>
  <p>The site is regenerated from the committed data files. Those files were exported from the verified master sheet. The changes page is generated from the changes tab.</p>
  <h2>What this site does not do</h2>
  <p>There are no tracking scripts, no email capture, and no affiliate links. An empty affiliate slot is marked on the home page and on country pages for later use.</p>
</section>
"""
    return layout(
        title=f"About and methodology | {SITE_NAME}",
        description="How Nomad Visa Index counts active digital nomad visas, handles blank figures, cites official sources, and assigns confidence levels.",
        path="about/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("About", "")],
    )


def build_disclaimer() -> str:
    body = """
<section class="page-head">
  <h1>Disclaimer</h1>
  <p class="lede">Nomad Visa Index is not legal advice, tax advice, or immigration advice.</p>
</section>
<section>
  <p>Visa rules change. Fees, income tests, and eligibility can differ by nationality and by the consulate or office that receives an application. A figure on this site is a record of what the cited source stated on the last-checked date.</p>
  <p>Before applying, read the official source linked on the country page and confirm the current rule with the responsible government office. Do not rely on this site as a substitute for professional advice.</p>
  <p>Confidence levels describe how the master sheet graded the source check. They are not a prediction that an application will succeed.</p>
</section>
"""
    return layout(
        title=f"Disclaimer | {SITE_NAME}",
        description="Nomad Visa Index is a comparison of published visa figures. It is not legal, tax, or immigration advice.",
        path="disclaimer/index.html",
        depth=1,
        body=body,
        crumbs=[("Home", "index.html"), ("Disclaimer", "")],
    )


def build_404() -> str:
    body = """
<section class="page-head">
  <h1>Page not found</h1>
  <p class="lede">That address is not part of the index. Use the comparison table or the full list.</p>
  <p><a href="index.html">Go to the comparison table</a></p>
</section>
"""
    return layout(
        title=f"Page not found | {SITE_NAME}",
        description="The requested Nomad Visa Index page was not found.",
        path="404.html",
        depth=0,
        body=body,
    )


def write_sitemap(paths: list[str]) -> None:
    urls = []
    for path in paths:
        if path == "404.html":
            continue
        urls.append(f"  <url><loc>{e(page_url(path))}</loc></url>")
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")


def write_robots() -> None:
    text = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )
    (ROOT / "robots.txt").write_text(text, encoding="utf-8")


def clean_generated() -> None:
    for folder in (
        "countries",
        "changes",
        "about",
        "disclaimer",
        "countries-with-digital-nomad-visas",
        "cheapest-digital-nomad-visas",
        "easiest-digital-nomad-visas",
        "income-requirements",
        "digital-nomad-visa-europe",
    ):
        path = ROOT / folder
        if path.exists():
            shutil.rmtree(path)


def latest_check(rows: list[dict]) -> str:
    dates = []
    for row in rows:
        value = row.get("last_verified")
        if value:
            try:
                dates.append(datetime.strptime(str(value)[:10], "%Y-%m-%d").date())
            except ValueError:
                continue
    if not dates:
        return NOT_STATED
    latest = max(dates)
    return f"{latest.day} {MONTHS[latest.month]} {latest.year}"


def fix_home_renewable_filter(html_text: str) -> str:
    broken = (
        '<option value="other">Other wording</option>'
        '<option value="">Not stated stays visible unless filtered</option>'
    )
    return html_text.replace(broken, '<option value="other">Other wording</option>')


def main() -> None:
    visas = load_json("visas.json")["rows"]
    changes = load_json("changes.json")["rows"]
    active = active_rows(visas)
    groups = other_rows(visas)
    published = [row for row in visas if is_published_country(row)]
    clean_generated()

    pages: list[str] = []

    home = fix_home_renewable_filter(build_home(active, groups, latest_check(active)))
    write_page("index.html", home)
    pages.append("index.html")

    for row in published:
        path = f"countries/{slugify(row['country'])}/index.html"
        write_page(path, build_country(row))
        pages.append(path)

    write_page("changes/index.html", build_changes(changes))
    pages.append("changes/index.html")
    write_page("countries-with-digital-nomad-visas/index.html", build_full_list(active))
    pages.append("countries-with-digital-nomad-visas/index.html")
    write_page("cheapest-digital-nomad-visas/index.html", build_cheapest(active))
    pages.append("cheapest-digital-nomad-visas/index.html")
    write_page("easiest-digital-nomad-visas/index.html", build_easiest(active))
    pages.append("easiest-digital-nomad-visas/index.html")
    write_page("income-requirements/index.html", build_income(active))
    pages.append("income-requirements/index.html")
    write_page("digital-nomad-visa-europe/index.html", build_europe(active))
    pages.append("digital-nomad-visa-europe/index.html")
    write_page("about/index.html", build_about(len(active)))
    pages.append("about/index.html")
    write_page("disclaimer/index.html", build_disclaimer())
    pages.append("disclaimer/index.html")
    write_page("404.html", build_404())
    pages.append("404.html")

    write_sitemap(pages)
    write_robots()

    manifest = {
        "active_count": len(active),
        "page_count": len([p for p in pages if p != "404.html"]),
        "html_files_including_404": len(pages),
    }
    (DATA / "build-manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    print(
        f"Built {manifest['page_count']} pages; active visas shown: {manifest['active_count']}"
    )


if __name__ == "__main__":
    main()
