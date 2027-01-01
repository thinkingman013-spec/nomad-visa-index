#!/usr/bin/env python3
"""Fail the build if the published active count does not match the data rules."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_ACTIVE = {"Anguilla"}


def main() -> None:
    visas = json.loads((ROOT / "data" / "visas.json").read_text(encoding="utf-8"))["rows"]
    expected = [
        row
        for row in visas
        if row.get("status") == "active" and row.get("country") not in EXCLUDED_ACTIVE
    ]
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    match = re.search(r'data-active-count="(\d+)"', html)
    if not match:
        raise SystemExit("Homepage is missing data-active-count")
    shown = int(match.group(1))
    if shown != len(expected):
        raise SystemExit(f"Active count mismatch: page shows {shown}, data has {len(expected)}")
    for banned in ("Aruba", "Saint Lucia", "Anguilla", "Barbados"):
        if f'data-country="{banned}"' in html:
            raise SystemExit(f"{banned} should not appear in the active homepage table")
    if "Barbados" not in html or "no official 2027 extension" not in html.lower():
        raise SystemExit("Homepage is missing the Barbados precaution note")
    published = "\n".join(
        path.read_text(encoding="utf-8")
        for path in ROOT.rglob("*.html")
    )
    for phrase in ("Previous unverified", "do not publish as verified", "Verification notes"):
        if phrase in published:
            raise SystemExit(f"Published HTML contains internal note text: {phrase}")
    config = json.loads((ROOT / "data" / "site-config.json").read_text(encoding="utf-8"))
    raw_verification = config.get("googleSiteVerification") or []
    if isinstance(raw_verification, str):
        tokens = [raw_verification.strip()] if raw_verification.strip() else []
    else:
        tokens = [str(token).strip() for token in raw_verification if str(token).strip()]
    if tokens:
        for token in tokens:
            tag = f'<meta name="google-site-verification" content="{token}" />'
            if tag not in html:
                raise SystemExit(f"Homepage is missing verification tag for {token}")
    elif 'name="google-site-verification"' in html:
        raise SystemExit("Homepage emits a verification tag while the token is empty")
    key = (config.get("indexNowKey") or "").strip()
    key_file = ROOT / f"{key}.txt"
    if not key or not key_file.exists() or key_file.read_text(encoding="utf-8").strip() != key:
        raise SystemExit("IndexNow key file is missing or does not match site-config.json")
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    if "<lastmod>" not in sitemap:
        raise SystemExit("Sitemap is missing lastmod")
    if 'href="countries/spain/index.html"' in html or 'href="about/index.html"' in html:
        raise SystemExit("Homepage still uses non-canonical index.html links")
    for required in (
        "compare/spain-vs-portugal/index.html",
        "digital-nomad-visa-asia/index.html",
        "digital-nomad-visa-under-1500/index.html",
        "tools/income-finder/index.html",
        "newsletter/index.html",
        "privacy/index.html",
        "advertise/index.html",
        "embed/index.html",
        "data/nomad-visa-index.csv",
        "changes/feed.xml",
    ):
        if not (ROOT / required).exists():
            raise SystemExit(f"Missing generated file: {required}")
    print(f"Active count OK: {shown}")


if __name__ == "__main__":
    main()
