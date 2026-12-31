#!/usr/bin/env python3
"""Export the verified master workbook to committed JSON data files.

Reads the 'visas' and 'changes' tabs. Does not read the affiliates tab.
"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from pathlib import Path

try:
    import openpyxl
except ImportError as exc:  # pragma: no cover
    raise SystemExit("openpyxl is required to export the workbook") from exc

ROOT = Path(__file__).resolve().parents[1]
VISA_COLUMNS = [
    "country",
    "region",
    "visa_name",
    "status",
    "min_income_monthly_usd",
    "income_original",
    "family_income_rules",
    "application_fee_usd",
    "initial_length_months",
    "renewable",
    "path_to_residency",
    "tax_treatment",
    "health_insurance_required",
    "processing_time",
    "apply_online",
    "official_source_url",
    "secondary_source_url",
    "last_verified",
    "confidence",
    "notes",
]
CHANGE_COLUMNS = [
    "date",
    "country",
    "change_type",
    "what_changed",
    "source_url",
    "confidence",
]
NUMERIC_VISA = {
    "min_income_monthly_usd",
    "application_fee_usd",
    "initial_length_months",
}


def cell_value(value):
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        text = value.strip()
        return text or None
    return value


def as_number(value):
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return int(number) if number.is_integer() else number
    text = str(value).strip().replace(",", "")
    if not text:
        return None
    number = float(text)
    return int(number) if number.is_integer() else number


def read_sheet(ws, columns):
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    header = [cell_value(c) for c in rows[0]]
    index = {name: header.index(name) for name in columns if name in header}
    missing = [name for name in columns if name not in index]
    if missing:
        raise SystemExit(f"Missing columns in {ws.title}: {missing}")
    records = []
    for raw in rows[1:]:
        if not raw or raw[index[columns[0]]] in (None, ""):
            continue
        record = {}
        for name in columns:
            value = cell_value(raw[index[name]])
            if name in NUMERIC_VISA:
                value = as_number(value)
            record[name] = value
        records.append(record)
    return records


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "master-data.xlsx"
    if not source.exists():
        raise SystemExit(f"Workbook not found: {source}")
    wb = openpyxl.load_workbook(source, data_only=True)
    visas = read_sheet(wb["visas"], VISA_COLUMNS)
    changes = read_sheet(wb["changes"], CHANGE_COLUMNS)
    out_dir = ROOT / "data"
    out_dir.mkdir(exist_ok=True)
    payload_visas = {
        "source": "master-data.xlsx",
        "tabs": ["visas"],
        "exported_columns": VISA_COLUMNS,
        "rows": visas,
    }
    payload_changes = {
        "source": "master-data.xlsx",
        "tabs": ["changes"],
        "exported_columns": CHANGE_COLUMNS,
        "rows": changes,
    }
    (out_dir / "visas.json").write_text(
        json.dumps(payload_visas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "changes.json").write_text(
        json.dumps(payload_changes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(visas)} visa rows and {len(changes)} change rows")


if __name__ == "__main__":
    main()
