"""Consulting table builder with horizontal-only borders, status pills, and native vector Harvey Balls."""

from __future__ import annotations

import re
from typing import Any

from .ir import (
    Paragraph,
    Rect,
    ShapeIR,
    SlideElement,
    TableCellIR,
    TableIR,
    estimate_text_width_pt,
)
from .tokens import DesignTokens

HARVEY_UNICODE_MAP: dict[str, int] = {
    "○": 0,
    "◔": 25,
    "◑": 50,
    "◕": 75,
    "●": 100,
}

HARVEY_PREFIX_RE = re.compile(r"^harvey\s*:\s*(0|25|50|75|100)%?$", re.IGNORECASE)
PILL_PREFIX_RE = re.compile(r"^pill\s*:\s*([^|]+)(?:\|(\w+))?$", re.IGNORECASE)
NUMERIC_RE = re.compile(r"^[+\-$€£¥(]?\s*\d[\d,.]*\s*[%xMBKTmbkt)]*$")


def _parse_cell(raw: Any, tokens: DesignTokens) -> tuple[str, int | None, tuple[str, str, str] | None, bool]:
    """Parse cell spec into (display_text, harvey_pct, pill_tuple, bold_flag)."""
    if isinstance(raw, dict):
        bold = bool(raw.get("bold", False))
        if raw.get("harvey") is not None:
            pct = _snap_harvey(int(raw["harvey"]))
            return ("", pct, None, bold)
        if raw.get("pill"):
            label = str(raw["pill"])
            tone = str(raw.get("tone", "accent")).lower()
            return ("", None, _resolve_pill(label, tone, tokens), True)
        text = str(raw.get("text", ""))
        return (text, None, None, bold)

    text = str(raw if raw is not None else "").strip()
    if text in HARVEY_UNICODE_MAP:
        return ("", HARVEY_UNICODE_MAP[text], None, False)
    m = HARVEY_PREFIX_RE.match(text)
    if m:
        return ("", _snap_harvey(int(m.group(1))), None, False)
    pm = PILL_PREFIX_RE.match(text)
    if pm:
        label = pm.group(1).strip()
        tone = (pm.group(2) or "accent").lower()
        return ("", None, _resolve_pill(label, tone, tokens), True)
    return (text, None, None, False)


def _snap_harvey(val: int) -> int:
    for snap in (0, 25, 50, 75, 100):
        if abs(val - snap) <= 12:
            return snap
    return 100 if val > 87 else 0


def _resolve_pill(label: str, tone: str, tokens: DesignTokens) -> tuple[str, str, str]:
    if tone in ("positive", "green", "high", "good", "on_track"):
        return (label, tokens.positive_bg, tokens.positive)
    if tone in ("negative", "red", "low", "risk", "critical"):
        return (label, tokens.negative_bg, tokens.negative)
    if tone in ("warning", "amber", "medium", "watch"):
        return (label, tokens.warning_bg, tokens.warning)
    if tone in ("neutral", "gray", "muted"):
        return (label, tokens.neutral_bg, tokens.text_secondary)
    return (label, tokens.surface_tint, tokens.accent_blue)


def emit_harvey_ball(
    prefix_id: str,
    cx: float,
    cy: float,
    diameter: float,
    pct: int,
    tokens: DesignTokens,
    *,
    color: str | None = None,
) -> list[ShapeIR]:
    """Emit crisp native vector Harvey Ball (0/25/50/75/100%) using circle + pie shapes."""
    ink = color or tokens.accent_navy
    rect = Rect(cx - diameter / 2.0, cy - diameter / 2.0, diameter, diameter)
    shapes: list[ShapeIR] = []

    if pct == 100:
        shapes.append(
            ShapeIR(
                id=f"{prefix_id}_hb_full",
                kind="ellipse",
                rect=rect,
                fill=ink,
                stroke=ink,
                stroke_width=1.0,
                role="harvey",
                z_index=28,
                allow_overlap=True,
            )
        )
        return shapes

    # Outer crisp hollow ring
    shapes.append(
        ShapeIR(
            id=f"{prefix_id}_hb_ring",
            kind="ellipse",
            rect=rect,
            fill=tokens.bg_light,
            stroke=ink,
            stroke_width=1.1,
            role="harvey",
            z_index=28,
            allow_overlap=True,
        )
    )
    if pct in (25, 50, 75):
        sweep = float(pct) * 3.6  # 90, 180, 270 degrees clockwise from 12 o'clock
        shapes.append(
            ShapeIR(
                id=f"{prefix_id}_hb_pie",
                kind="pie",
                rect=rect.inset(0.4, 0.4, 0.4, 0.4),
                fill=ink,
                stroke=ink,
                stroke_width=0.25,
                start_angle=270.0,  # 12 o'clock in OOXML degrees (0=3 o'clock, clockwise)
                sweep_angle=sweep,
                role="harvey",
                z_index=29,
                allow_overlap=True,
            )
        )
    return shapes


def build_table_elements(
    prefix_id: str,
    area: Rect,
    table_spec: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    """Compile a consulting table with native Harvey Balls, status pills, and optional legend/takeaway."""
    elems: list[SlideElement] = []
    headers: list[str] = [str(h) for h in table_spec.get("headers", [])]
    raw_rows: list[list[Any]] = table_spec.get("rows", [])
    if not headers and not raw_rows:
        return elems

    n_cols = len(headers) if headers else max((len(r) for r in raw_rows), default=1)
    header_style = str(table_spec.get("header_style", "dark")).lower()
    highlight_cols = {int(c) for c in table_spec.get("highlight_cols", [])}
    highlight_rows = {int(r) for r in table_spec.get("highlight_rows", [])}
    col_aligns_in: list[str] = [str(a).lower() for a in table_spec.get("column_alignments", [])]

    # Parse all cells first to detect Harvey balls and numeric columns
    parsed_rows: list[list[tuple[str, int | None, tuple[str, str, str] | None, bool]]] = []
    has_harvey = False
    col_numeric_hits = [0] * n_cols
    col_harvey_hits = [0] * n_cols

    for r in raw_rows:
        prow: list[tuple[str, int | None, tuple[str, str, str] | None, bool]] = []
        for ci in range(n_cols):
            cell_raw = r[ci] if ci < len(r) else ""
            txt, hb, pill, bld = _parse_cell(cell_raw, tokens)
            if hb is not None:
                has_harvey = True
                col_harvey_hits[ci] += 1
            elif txt and NUMERIC_RE.match(txt):
                col_numeric_hits[ci] += 1
            prow.append((txt, hb, pill, bld))
        parsed_rows.append(prow)

    # Resolve column alignments (numeric right-aligned, harvey/pill centered, first col left)
    col_aligns: list[str] = []
    for ci in range(n_cols):
        if ci < len(col_aligns_in) and col_aligns_in[ci] in ("left", "center", "right"):
            col_aligns.append(col_aligns_in[ci])
        elif col_harvey_hits[ci] > 0:
            col_aligns.append("center")
        elif ci > 0 and col_numeric_hits[ci] >= max(1, len(parsed_rows) // 2):
            col_aligns.append("right")
        else:
            col_aligns.append("left")

    # Reserve bottom strip for Harvey legend and/or takeaway banner
    takeaway = str(table_spec.get("takeaway", ""))
    harvey_legend_txt = table_spec.get("harvey_legend")
    show_hb_legend = has_harvey and harvey_legend_txt is not False
    hb_leg_h = 22.0 if show_hb_legend else 0.0
    takeaway_h = 34.0 if takeaway else 0.0
    table_h_avail = max(80.0, area.h - hb_leg_h - takeaway_h - (8.0 if hb_leg_h else 0.0) - (8.0 if takeaway_h else 0.0))

    # Column widths
    raw_weights = table_spec.get("column_widths")
    if isinstance(raw_weights, list) and len(raw_weights) == n_cols:
        wsum = sum(max(0.1, float(w)) for w in raw_weights)
        col_widths = [(max(0.1, float(w)) / wsum) * area.w for w in raw_weights]
    else:
        # Auto-weight: wider first column, narrower Harvey Ball columns
        weights: list[float] = []
        for ci in range(n_cols):
            if ci == 0:
                weights.append(2.0)
            elif col_harvey_hits[ci] > 0:
                weights.append(0.95)
            else:
                weights.append(1.25)
        wsum = sum(weights)
        col_widths = [(w / wsum) * area.w for w in weights]

    # Row heights
    total_rows = (1 if headers else 0) + len(parsed_rows)
    hdr_h = min(36.0, max(26.0, table_h_avail * 0.14)) if headers else 0.0
    body_h_each = min(44.0, max(22.0, (table_h_avail - hdr_h) / max(1, len(parsed_rows))))
    row_heights = ([hdr_h] if headers else []) + [body_h_each] * len(parsed_rows)
    actual_table_h = sum(row_heights)
    table_rect = Rect(area.x, area.y, area.w, actual_table_h)

    table_rows: list[list[TableCellIR]] = []
    if headers:
        h_row: list[TableCellIR] = []
        for ci, htext in enumerate(headers):
            is_dark = header_style == "dark"
            is_hl_col = ci in highlight_cols
            hfill = (tokens.accent_blue if is_hl_col else tokens.table_header_dark) if is_dark else (tokens.table_highlight if is_hl_col else tokens.table_header_light)
            hfg = tokens.text_inverse if is_dark else (tokens.accent_blue if is_hl_col else tokens.text_primary)
            h_row.append(
                TableCellIR(
                    text=htext,
                    fill=hfill,
                    text_color=hfg,
                    font_family=tokens.body_font,
                    font_size=9.2,
                    bold=True,
                    align=col_aligns[ci],
                    valign="middle",
                )
            )
        table_rows.append(h_row)

    # Track overlay positions for native vector Harvey Balls and status pills
    overlay_shapes: list[ShapeIR] = []
    col_xs: list[float] = []
    cx_acc = table_rect.x
    for cw in col_widths:
        col_xs.append(cx_acc)
        cx_acc += cw

    cur_y = table_rect.y + hdr_h
    cell_font = 8.8 if total_rows <= 8 else 8.0

    for ri, prow in enumerate(parsed_rows):
        is_hl_row = ri in highlight_rows
        trow: list[TableCellIR] = []
        rh = row_heights[ri + (1 if headers else 0)]

        for ci, (txt, hb, pill, bld) in enumerate(prow):
            is_hl_col = ci in highlight_cols
            if is_hl_row:
                cfill = tokens.table_highlight
            elif is_hl_col:
                cfill = tokens.table_highlight
            elif ri % 2 == 1:
                cfill = tokens.table_row_alt
            else:
                cfill = tokens.bg_light

            trow.append(
                TableCellIR(
                    text=txt,
                    fill=cfill,
                    text_color=tokens.text_primary if (ci == 0 or is_hl_row or is_hl_col or bld) else tokens.text_body,
                    font_family=tokens.body_font,
                    font_size=cell_font,
                    bold=(ci == 0 or is_hl_row or bld),
                    align=col_aligns[ci],
                    valign="middle",
                    harvey=hb,
                    pill=pill,
                )
            )

            cell_cx = col_xs[ci] + col_widths[ci] / 2.0
            cell_cy = cur_y + rh / 2.0
            if hb is not None:
                diam = min(14.5, max(10.0, min(col_widths[ci], rh) * 0.48))
                hb_color = tokens.accent_blue if (is_hl_col or is_hl_row) else tokens.accent_navy
                overlay_shapes.extend(emit_harvey_ball(f"{prefix_id}_r{ri}_c{ci}", cell_cx, cell_cy, diam, hb, tokens, color=hb_color))
            elif pill is not None:
                plbl, pbg, pfg = pill
                pw = min(col_widths[ci] - 10.0, max(44.0, estimate_text_width_pt(plbl, 7.8, tokens.body_font, bold=True) + 14.0))
                ph = min(17.5, rh - 6.0)
                overlay_shapes.append(
                    ShapeIR(
                        id=f"{prefix_id}_pill_r{ri}_c{ci}",
                        kind="round_rect",
                        rect=Rect(cell_cx - pw / 2.0, cell_cy - ph / 2.0, pw, ph),
                        fill=pbg,
                        paragraphs=[
                            Paragraph.simple(
                                plbl,
                                font_family=tokens.body_font,
                                font_size=7.8,
                                bold=True,
                                color=pfg,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(3.0, 0.0, 3.0, 0.0),
                        role="badge",
                        z_index=28,
                        allow_overlap=True,
                    )
                )

        table_rows.append(trow)
        cur_y += rh

    elems.append(
        TableIR(
            id=f"{prefix_id}_tbl",
            rect=table_rect,
            col_widths=col_widths,
            row_heights=row_heights,
            rows=table_rows,
            header_style=header_style,
            border_color=tokens.rule_subtle,
            header_border_color=tokens.accent_navy,
            role="table",
            z_index=15,
        )
    )
    elems.extend(overlay_shapes)

    # Harvey Ball legend below table
    footer_cursor_y = table_rect.bottom + 8.0
    if show_hb_legend:
        legend_pairs = [
            (0, "None / 0%"),
            (25, "Low / 25%"),
            (50, "Moderate / 50%"),
            (75, "High / 75%"),
            (100, "Full / 100%"),
        ]
        lx = area.x
        cy = footer_cursor_y + hb_leg_h / 2.0
        for pct, lbl in legend_pairs:
            elems.extend(emit_harvey_ball(f"{prefix_id}_hleg_{pct}", lx + 6.0, cy, 10.5, pct, tokens))
            lw = estimate_text_width_pt(lbl, 8.0, tokens.body_font) + 8.0
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_hleg_tx_{pct}",
                    kind="textbox",
                    rect=Rect(lx + 15.0, footer_cursor_y, lw, hb_leg_h),
                    paragraphs=[
                        Paragraph.simple(
                            lbl,
                            font_family=tokens.body_font,
                            font_size=8.0,
                            color=tokens.text_secondary,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="legend",
                    z_index=24,
                    allow_overlap=True,
                )
            )
            lx += 15.0 + lw + 12.0
        footer_cursor_y += hb_leg_h + 6.0

    # Optional bottom takeaway banner
    if takeaway:
        ty = min(footer_cursor_y, area.bottom - takeaway_h)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_takeaway",
                kind="rect",
                rect=Rect(area.x, ty, area.w, takeaway_h),
                fill=tokens.surface_tint,
                stroke=tokens.card_border,
                stroke_width=0.5,
                paragraphs=[
                    Paragraph.simple(
                        takeaway,
                        font_family=tokens.body_font,
                        font_size=9.2,
                        bold=True,
                        color=tokens.text_primary,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(12.0, 4.0, 10.0, 4.0),
                role="container",
                z_index=18,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_takeaway_bar",
                kind="rect",
                rect=Rect(area.x, ty, 3.5, takeaway_h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=20,
                allow_overlap=True,
            )
        )

    return elems
