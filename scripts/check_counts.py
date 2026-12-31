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
    for banned in ("Aruba", "Saint Lucia", "Anguilla"):
        if f'data-country="{banned}"' in html:
            raise SystemExit(f"{banned} should not appear in homepage listings")
    print(f"Active count OK: {shown}")


if __name__ == "__main__":
    main()
