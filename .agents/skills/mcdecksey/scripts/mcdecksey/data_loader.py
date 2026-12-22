"""CSV and Excel (.xlsx) data ingestion for McDecksey charts and comparison tables."""

from __future__ import annotations

import copy
import csv
from pathlib import Path
from typing import Any


def _to_float(val: Any) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val or "").strip().replace(",", "").replace("$", "").replace("%", "").replace("€", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def _read_tabular_rows(data_ref: dict[str, Any], base_dir: Path | None = None) -> list[list[Any]]:
    raw_file = str(data_ref.get("file") or data_ref.get("path") or "").strip()
    if not raw_file:
        raise ValueError("data_ref requires a 'file' path")
    p = Path(raw_file)
    if not p.is_absolute() and base_dir is not None:
        p = (base_dir / p).resolve()
    if not p.is_file():
        raise FileNotFoundError(f"data_ref file not found: {p}")

    suffix = p.suffix.lower()
    if suffix == ".csv":
        with p.open("r", encoding="utf-8-sig", newline="") as fh:
            return [row for row in csv.reader(fh) if any(str(c).strip() for c in row)]

    if suffix in (".xlsx", ".xlsm"):
        import openpyxl

        wb = openpyxl.load_workbook(str(p), data_only=True, read_only=True)
        try:
            sheet_name = data_ref.get("sheet")
            ws = wb[str(sheet_name)] if sheet_name and str(sheet_name) in wb.sheetnames else wb.active
            cell_range = data_ref.get("range")
            if cell_range:
                grid = [[cell.value for cell in row] for row in ws[str(cell_range)]]
            else:
                grid = [list(row) for row in ws.iter_rows(values_only=True)]
            return [row for row in grid if any(c is not None and str(c).strip() for c in row)]
        finally:
            wb.close()

    raise ValueError(f"Unsupported data_ref file format '{suffix}' (supported: .csv, .xlsx)")


def hydrate_chart_data_ref(chart_spec: dict[str, Any], *, base_dir: Path | None = None) -> dict[str, Any]:
    """Resolve optional chart_spec['data_ref'] into categories/series/steps/segments."""
    data_ref = chart_spec.get("data_ref")
    if not isinstance(data_ref, dict):
        return chart_spec

    rows = _read_tabular_rows(data_ref, base_dir=base_dir)
    if len(rows) < 2:
        return chart_spec

    hydrated = copy.deepcopy(chart_spec)
    ctype = str(hydrated.get("type", "clustered_column")).strip().lower()

    if ctype == "waterfall":
        steps = []
        for idx, row in enumerate(rows[1:]):
            lbl = str(row[0] or "").strip()
            val = _to_float(row[1]) if len(row) > 1 else 0.0
            stype = str(row[2]).strip().lower() if len(row) > 2 and row[2] else ""
            if stype not in ("total", "subtotal", "delta"):
                stype = "total" if idx in (0, len(rows) - 2) else "delta"
            steps.append({"label": lbl, "value": val, "type": stype})
        hydrated["steps"] = steps
        return hydrated

    if ctype == "donut":
        segs = []
        for idx, row in enumerate(rows[1:]):
            segs.append(
                {
                    "label": str(row[0] or "").strip(),
                    "value": _to_float(row[1]) if len(row) > 1 else 0.0,
                    "focal": idx == 0,
                }
            )
        hydrated["segments"] = segs
        return hydrated

    # Standard tabular chart: col 0 = categories, cols 1..N = series
    headers = [str(h or f"Series {i}").strip() for i, h in enumerate(rows[0][1:], start=1)]
    categories = [str(r[0] or "").strip() for r in rows[1:]]
    series = []
    for si, sname in enumerate(headers):
        vals = [_to_float(r[si + 1]) if len(r) > si + 1 else 0.0 for r in rows[1:]]
        series.append({"name": sname, "values": vals, "focal": si == len(headers) - 1})
    hydrated["categories"] = categories
    hydrated["series"] = series
    return hydrated


def hydrate_table_data_ref(table_spec: dict[str, Any], *, base_dir: Path | None = None) -> dict[str, Any]:
    """Resolve optional table_spec['data_ref'] into headers and rows."""
    data_ref = table_spec.get("data_ref")
    if not isinstance(data_ref, dict):
        return table_spec

    rows = _read_tabular_rows(data_ref, base_dir=base_dir)
    if len(rows) < 2:
        return table_spec

    hydrated = copy.deepcopy(table_spec)
    hydrated["headers"] = [str(h or "").strip() for h in rows[0]]
    hydrated["rows"] = [["" if c is None else str(c).strip() for c in r] for r in rows[1:]]
    return hydrated
