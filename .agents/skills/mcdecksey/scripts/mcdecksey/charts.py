"""All 9 consulting chart builders (native PPTX charts + vector Google Slides & precision exhibits)."""

from __future__ import annotations

import math
from typing import Any

from .ir import (
    LineIR,
    NativePptxChartIR,
    Paragraph,
    Rect,
    ShapeIR,
    SlideElement,
    TextRun,
    estimate_text_width_pt,
    format_value,
    wrap_label,
)
from .tokens import DesignTokens, contrast_text_color


def _nice_ceiling(max_val: float) -> float:
    """Round a positive maximum up to a clean consulting axis ceiling."""
    if max_val <= 0:
        return 10.0
    exp = math.floor(math.log10(max_val))
    base = 10.0**exp
    norm = max_val / base
    for step in (1.0, 1.2, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0):
        if norm <= step + 1e-9:
            return step * base
    return 10.0 * base


def _resolve_series_colors(
    series_list: list[dict[str, Any]],
    tokens: DesignTokens,
    *,
    is_stacked: bool = False,
) -> list[str]:
    """Assign consulting focal-vs-muted or sequential colors to series."""
    has_focal = any(bool(s.get("focal")) for s in series_list)
    seq = tokens.chart_sequential
    cat = tokens.chart_categorical
    muted_pool = [tokens.chart_muted, tokens.chart_muted_2, "#64748B", "#CBD5E1"]
    focal_pool = [tokens.chart_focal, tokens.chart_navy, tokens.chart_cyan]
    f_idx = 0
    m_idx = 0
    colors: list[str] = []
    for i, s in enumerate(series_list):
        if s.get("color"):
            colors.append(tokens.resolve_color(s["color"]))
        elif has_focal:
            if s.get("focal"):
                colors.append(focal_pool[f_idx % len(focal_pool)])
                f_idx += 1
            else:
                colors.append(muted_pool[m_idx % len(muted_pool)])
                m_idx += 1
        elif is_stacked:
            # Put deepest navy on bottom, electric blue / cyan / muted higher up
            colors.append(seq[i % len(seq)])
        elif len(series_list) == 1:
            colors.append(tokens.chart_focal)
        else:
            colors.append(cat[i % len(cat)])
    return colors


def _build_inline_legend(
    prefix_id: str,
    rect: Rect,
    items: list[tuple[str, str]],
    tokens: DesignTokens,
    *,
    align: str = "left",
    font_size: float = 8.5,
) -> list[ShapeIR]:
    """Build a single-row crisp horizontal swatch legend inside rect."""
    shapes: list[ShapeIR] = []
    if not items:
        return shapes
    swatch_size = 8.0
    gap_swatch_text = 4.0
    gap_items = 14.0
    item_widths: list[float] = []
    for label, _ in items:
        tw = estimate_text_width_pt(label, font_size, tokens.body_font, bold=False) + 6.0
        item_widths.append(swatch_size + gap_swatch_text + tw)
    total_w = sum(item_widths) + gap_items * max(0, len(items) - 1)
    if align == "right":
        cur_x = max(rect.x, rect.right - total_w)
    elif align == "center":
        cur_x = max(rect.x, rect.cx - total_w / 2.0)
    else:
        cur_x = rect.x

    cy = rect.y + rect.h / 2.0
    for idx, ((label, color), iw) in enumerate(zip(items, item_widths, strict=False)):
        if cur_x + swatch_size > rect.right:
            break
        shapes.append(
            ShapeIR(
                id=f"{prefix_id}_leg_sw_{idx}",
                kind="rect",
                rect=Rect(cur_x, cy - swatch_size / 2.0, swatch_size, swatch_size),
                fill=color,
                role="legend",
                z_index=25,
                allow_overlap=True,
            )
        )
        tx = cur_x + swatch_size + gap_swatch_text
        tw = min(iw - swatch_size - gap_swatch_text, max(16.0, rect.right - tx))
        shapes.append(
            ShapeIR(
                id=f"{prefix_id}_leg_tx_{idx}",
                kind="textbox",
                rect=Rect(tx, rect.y, tw, rect.h),
                paragraphs=[
                    Paragraph.simple(
                        label,
                        font_family=tokens.body_font,
                        font_size=font_size,
                        color=tokens.text_secondary,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="legend",
                z_index=25,
                allow_overlap=True,
            )
        )
        cur_x += iw + gap_items
    return shapes


def _build_cagr_bridge(
    prefix_id: str,
    x_start: float,
    y_start: float,
    x_end: float,
    y_end: float,
    y_top: float,
    label: str,
    tokens: DesignTokens,
) -> list[ShapeIR | LineIR]:
    """Build a consulting stepped CAGR / delta bridge arrow with centered oval badge."""
    elems: list[ShapeIR | LineIR] = []
    # Vertical rise from start column top to bridge rail
    if y_start > y_top + 2.0:
        elems.append(
            LineIR(
                id=f"{prefix_id}_cagr_v1",
                x1=x_start,
                y1=y_start,
                x2=x_start,
                y2=y_top,
                color=tokens.accent_navy,
                width=1.0,
                role="annotation",
                z_index=30,
            )
        )
    # Horizontal top rail
    elems.append(
        LineIR(
            id=f"{prefix_id}_cagr_h",
            x1=x_start,
            y1=y_top,
            x2=x_end,
            y2=y_top,
            color=tokens.accent_navy,
            width=1.0,
            role="annotation",
            z_index=30,
        )
    )
    # Vertical drop with arrow pointing down to end column top
    drop_y2 = max(y_top + 8.0, y_end)
    elems.append(
        LineIR(
            id=f"{prefix_id}_cagr_v2",
            x1=x_end,
            y1=y_top,
            x2=x_end,
            y2=drop_y2,
            color=tokens.accent_navy,
            width=1.0,
            end_arrow=True,
            role="annotation",
            z_index=30,
        )
    )
    # Bordered oval badge centered on top rail (inscribed box of an ellipse is ~70% width)
    raw_tw = estimate_text_width_pt(label, 8.2, tokens.body_font, bold=True)
    badge_w = max(84.0, min(176.0, raw_tw * 1.55 + 26.0))
    badge_h = 24.0
    bx = (x_start + x_end) / 2.0 - badge_w / 2.0
    by = y_top - badge_h / 2.0
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_cagr_badge",
            kind="ellipse",
            rect=Rect(bx, by, badge_w, badge_h),
            fill=tokens.bg_light,
            stroke=tokens.accent_blue,
            stroke_width=1.25,
            paragraphs=[
                Paragraph.simple(
                    label,
                    font_family=tokens.body_font,
                    font_size=8.2,
                    bold=True,
                    color=tokens.accent_blue,
                    align="center",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(4.0, 1.0, 4.0, 1.0),
            role="badge",
            z_index=35,
            allow_overlap=True,
        )
    )
    return elems


# ---------------------------------------------------------------------------
# Vector companion builders for Google Slides (also used for precision charts)
# ---------------------------------------------------------------------------


def _vector_column_chart(
    prefix_id: str,
    plot_rect: Rect,
    categories: list[str],
    series: list[dict[str, Any]],
    colors: list[str],
    tokens: DesignTokens,
    *,
    mode: str,  # clustered | stacked | 100_stacked
    y_max: float,
    value_prefix: str = "",
    value_suffix: str = "",
    decimals: int = 0,
    show_totals: bool = False,
    column_totals: list[str] | None = None,
) -> list[ShapeIR | LineIR]:
    """Render crisp vector column bars, baseline axis, and direct labels."""
    elems: list[ShapeIR | LineIR] = []
    n_cat = max(1, len(categories))
    n_ser = max(1, len(series))
    cat_label_h = 28.0
    top_pad = 18.0 if (show_totals or column_totals or mode == "clustered") else 8.0
    bar_area = Rect(
        plot_rect.x + 8.0,
        plot_rect.y + top_pad,
        max(40.0, plot_rect.w - 16.0),
        max(40.0, plot_rect.h - cat_label_h - top_pad),
    )
    base_y = bar_area.bottom

    # Horizontal subtle gridlines (3 levels)
    for frac in (0.333, 0.667, 1.0):
        gy = base_y - frac * bar_area.h
        elems.append(
            LineIR(
                id=f"{prefix_id}_grid_{int(frac * 100)}",
                x1=bar_area.x,
                y1=gy,
                x2=bar_area.right,
                y2=gy,
                color=tokens.rule_gridline,
                width=0.5,
                role="chart_grid",
                z_index=12,
            )
        )

    # Zero baseline axis
    elems.append(
        LineIR(
            id=f"{prefix_id}_axis_x",
            x1=bar_area.x,
            y1=base_y,
            x2=bar_area.right,
            y2=base_y,
            color=tokens.rule_axis,
            width=0.75,
            role="chart_axis",
            z_index=22,
        )
    )

    slot_w = bar_area.w / n_cat
    for ci, cat in enumerate(categories):
        slot_x = bar_area.x + ci * slot_w
        cx = slot_x + slot_w / 2.0

        if mode == "clustered":
            group_w = slot_w * 0.68
            inner_gap = 2.0 if n_ser > 1 else 0.0
            bw = max(6.0, (group_w - inner_gap * (n_ser - 1)) / n_ser)
            gx0 = cx - group_w / 2.0
            for si, ser in enumerate(series):
                vals = ser.get("values", [])
                val = float(vals[ci]) if ci < len(vals) else 0.0
                bh = max(2.0, (max(0.0, val) / max(1e-6, y_max)) * bar_area.h)
                bx = gx0 + si * (bw + inner_gap)
                by = base_y - bh
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_bar_{ci}_{si}",
                        kind="rect",
                        rect=Rect(bx, by, bw, bh),
                        fill=colors[si],
                        role="chart_bar",
                        z_index=18,
                        allow_overlap=True,
                    )
                )
                lbl = format_value(val, prefix=value_prefix, suffix=value_suffix, decimals=decimals)
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_dl_{ci}_{si}",
                        kind="textbox",
                        rect=Rect(bx - 6.0, max(plot_rect.y, by - 14.0), bw + 12.0, 13.0),
                        paragraphs=[
                            Paragraph.simple(
                                lbl,
                                font_family=tokens.body_font,
                                font_size=8.0,
                                bold=bool(ser.get("focal") or n_ser == 1),
                                color=tokens.text_primary if (ser.get("focal") or n_ser == 1) else tokens.text_secondary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="bottom",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=26,
                        allow_overlap=True,
                    )
                )
        else:
            bw = min(56.0, slot_w * 0.54)
            bx = cx - bw / 2.0
            raw_vals = [float(s["values"][ci]) if ci < len(s.get("values", [])) else 0.0 for s in series]
            col_sum = sum(max(0.0, v) for v in raw_vals)
            denom = col_sum if (mode == "100_stacked" and col_sum > 0) else max(1e-6, y_max)
            cur_bottom = base_y
            for si, val in enumerate(raw_vals):
                if val <= 0:
                    continue
                sh = max(1.5, (val / denom) * bar_area.h)
                sy = cur_bottom - sh
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_sbar_{ci}_{si}",
                        kind="rect",
                        rect=Rect(bx, sy, bw, sh),
                        fill=colors[si],
                        stroke=tokens.bg_light,
                        stroke_width=0.5,
                        role="chart_bar",
                        z_index=18,
                        allow_overlap=True,
                    )
                )
                if sh >= 14.0 and bw >= 22.0:
                    if mode == "100_stacked":
                        pct = (val / col_sum) * 100.0 if col_sum > 0 else 0.0
                        dl = f"{pct:.0f}%"
                    else:
                        dl = format_value(val, prefix=value_prefix, suffix=value_suffix, decimals=decimals)
                    elems.append(
                        ShapeIR(
                            id=f"{prefix_id}_sdl_{ci}_{si}",
                            kind="textbox",
                            rect=Rect(bx, sy, bw, sh),
                            paragraphs=[
                                Paragraph.simple(
                                    dl,
                                    font_family=tokens.body_font,
                                    font_size=8.0,
                                    bold=False,
                                    color=contrast_text_color(colors[si]),
                                    align="center",
                                    space_after=0.0,
                                )
                            ],
                            valign="middle",
                            padding=(1.0, 0.0, 1.0, 0.0),
                            role="chart_label",
                            z_index=24,
                            allow_overlap=True,
                        )
                    )
                cur_bottom = sy

            top_label: str | None = None
            if column_totals and ci < len(column_totals):
                top_label = str(column_totals[ci])
            elif show_totals and mode == "stacked":
                top_label = format_value(col_sum, prefix=value_prefix, suffix=value_suffix, decimals=decimals)
            if top_label:
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_tot_{ci}",
                        kind="textbox",
                        rect=Rect(cx - slot_w * 0.45, max(plot_rect.y, cur_bottom - 15.0), slot_w * 0.9, 14.0),
                        paragraphs=[
                            Paragraph.simple(
                                top_label,
                                font_family=tokens.body_font,
                                font_size=8.5,
                                bold=True,
                                color=tokens.text_primary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="bottom",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=26,
                        allow_overlap=True,
                    )
                )

        # Category axis label
        wrapped = wrap_label(str(cat), max_chars=max(8, int(slot_w / 5.2)))
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_cat_{ci}",
                kind="textbox",
                rect=Rect(slot_x + 1.0, base_y + 3.0, slot_w - 2.0, cat_label_h - 3.0),
                paragraphs=[
                    Paragraph.simple(
                        wrapped,
                        font_family=tokens.body_font,
                        font_size=8.5,
                        color=tokens.text_secondary,
                        align="center",
                        space_after=0.0,
                        line_spacing=1.08,
                    )
                ],
                valign="top",
                padding=(1.0, 0.0, 1.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )
    return elems


def _vector_horizontal_bar_chart(
    prefix_id: str,
    plot_rect: Rect,
    categories: list[str],
    series: list[dict[str, Any]],
    colors: list[str],
    highlight_indices: set[int],
    tokens: DesignTokens,
    *,
    value_prefix: str = "",
    value_suffix: str = "",
    decimals: int = 0,
) -> list[ShapeIR | LineIR]:
    """Render horizontal bar chart cleanly as native vector shapes (for Google Slides)."""
    elems: list[ShapeIR | LineIR] = []
    n_cat = max(1, len(categories))
    n_ser = max(1, len(series))
    max_label_w = max((estimate_text_width_pt(str(c), 8.5, tokens.body_font) for c in categories), default=60.0)
    label_w = min(plot_rect.w * 0.34, max(76.0, max_label_w + 14.0))
    val_pad_r = 44.0
    bar_x0 = plot_rect.x + label_w
    bar_max_w = max(40.0, plot_rect.w - label_w - val_pad_r)

    all_vals = [float(v) for s in series for v in s.get("values", [])]
    max_val = _nice_ceiling(max(all_vals, default=10.0))

    # Vertical zero axis
    elems.append(
        LineIR(
            id=f"{prefix_id}_hbar_axis",
            x1=bar_x0,
            y1=plot_rect.y + 4.0,
            x2=bar_x0,
            y2=plot_rect.bottom - 4.0,
            color=tokens.rule_axis,
            width=0.75,
            role="chart_axis",
            z_index=22,
        )
    )

    row_h = (plot_rect.h - 8.0) / n_cat
    for ci, cat in enumerate(categories):
        ry = plot_rect.y + 4.0 + ci * row_h
        is_hl = ci in highlight_indices
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_hcat_{ci}",
                kind="textbox",
                rect=Rect(plot_rect.x, ry, label_w - 6.0, row_h),
                paragraphs=[
                    Paragraph.simple(
                        str(cat),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=is_hl,
                        color=tokens.text_primary if is_hl else tokens.text_secondary,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 2.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )
        group_h = min(row_h * 0.66, 24.0 * n_ser)
        bh = max(6.0, (group_h - 2.0 * (n_ser - 1)) / n_ser)
        gy0 = ry + (row_h - group_h) / 2.0
        for si, ser in enumerate(series):
            vals = ser.get("values", [])
            val = float(vals[ci]) if ci < len(vals) else 0.0
            bw = max(3.0, (max(0.0, val) / max(1e-6, max_val)) * bar_max_w)
            by = gy0 + si * (bh + 2.0)
            fill = colors[si]
            if n_ser == 1 and highlight_indices:
                fill = tokens.chart_focal if is_hl else tokens.chart_muted
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_hbar_{ci}_{si}",
                    kind="rect",
                    rect=Rect(bar_x0, by, bw, bh),
                    fill=fill,
                    role="chart_bar",
                    z_index=18,
                    allow_overlap=True,
                )
            )
            lbl = format_value(val, prefix=value_prefix, suffix=value_suffix, decimals=decimals)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_hval_{ci}_{si}",
                    kind="textbox",
                    rect=Rect(bar_x0 + bw + 4.0, by - 1.0, val_pad_r - 4.0, bh + 2.0),
                    paragraphs=[
                        Paragraph.simple(
                            lbl,
                            font_family=tokens.body_font,
                            font_size=8.5,
                            bold=is_hl or n_ser == 1,
                            color=tokens.text_primary if (is_hl or n_ser == 1) else tokens.text_secondary,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="chart_label",
                    z_index=24,
                    allow_overlap=True,
                )
            )
    return elems


def _vector_line_chart(
    prefix_id: str,
    plot_rect: Rect,
    categories: list[str],
    series: list[dict[str, Any]],
    colors: list[str],
    tokens: DesignTokens,
    *,
    y_min: float,
    y_max: float,
    forecast_start_index: int | None = None,
    value_prefix: str = "",
    value_suffix: str = "",
    decimals: int = 0,
) -> list[ShapeIR | LineIR]:
    """Render vector line chart with markers and optional forecast zone (for Google Slides)."""
    elems: list[ShapeIR | LineIR] = []
    n_cat = max(2, len(categories))
    left_pad = 36.0
    right_pad = 16.0
    top_pad = 16.0
    bot_pad = 24.0
    area = Rect(
        plot_rect.x + left_pad,
        plot_rect.y + top_pad,
        max(40.0, plot_rect.w - left_pad - right_pad),
        max(40.0, plot_rect.h - top_pad - bot_pad),
    )

    def x_for(idx: int) -> float:
        return area.x + (idx / max(1, n_cat - 1)) * area.w

    def y_for(val: float) -> float:
        frac = (val - y_min) / max(1e-6, y_max - y_min)
        return area.bottom - max(0.0, min(1.0, frac)) * area.h

    # Optional shaded forecast zone
    if forecast_start_index is not None and 0 < forecast_start_index < n_cat:
        fx = x_for(forecast_start_index)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_fc_bg",
                kind="rect",
                rect=Rect(fx, area.y, area.right - fx, area.h),
                fill=tokens.surface_subtle,
                role="background",
                z_index=10,
                allow_overlap=True,
            )
        )
        elems.append(
            LineIR(
                id=f"{prefix_id}_fc_div",
                x1=fx,
                y1=area.y,
                x2=fx,
                y2=area.bottom,
                color=tokens.rule_axis,
                width=0.75,
                dash="dash",
                role="chart_grid",
                z_index=15,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_fc_lbl",
                kind="textbox",
                rect=Rect(fx + 4.0, area.y + 2.0, min(70.0, area.right - fx - 4.0), 14.0),
                paragraphs=[
                    Paragraph.simple(
                        "Forecast",
                        font_family=tokens.body_font,
                        font_size=8.0,
                        italic=True,
                        color=tokens.text_muted,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=22,
                allow_overlap=True,
            )
        )

    # Horizontal gridlines + Y ticks
    for step in range(4):
        frac = step / 3.0
        yv = y_min + frac * (y_max - y_min)
        gy = y_for(yv)
        elems.append(
            LineIR(
                id=f"{prefix_id}_lgrid_{step}",
                x1=area.x,
                y1=gy,
                x2=area.right,
                y2=gy,
                color=tokens.rule_axis if step == 0 else tokens.rule_gridline,
                width=0.75 if step == 0 else 0.5,
                role="chart_grid",
                z_index=12,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ytick_{step}",
                kind="textbox",
                rect=Rect(plot_rect.x, gy - 7.0, left_pad - 4.0, 14.0),
                paragraphs=[
                    Paragraph.simple(
                        format_value(yv, prefix=value_prefix, suffix=value_suffix, decimals=decimals),
                        font_family=tokens.body_font,
                        font_size=7.5,
                        color=tokens.text_muted,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=22,
                allow_overlap=True,
            )
        )

    # Series polylines + circular markers
    for si, ser in enumerate(series):
        vals = [float(v) for v in ser.get("values", [])]
        col = colors[si]
        dash = "dash" if ser.get("dashed") else "solid"
        for i in range(len(vals) - 1):
            elems.append(
                LineIR(
                    id=f"{prefix_id}_lseg_{si}_{i}",
                    x1=x_for(i),
                    y1=y_for(vals[i]),
                    x2=x_for(i + 1),
                    y2=y_for(vals[i + 1]),
                    color=col,
                    width=tokens.chart_line_pt,
                    dash=dash,
                    role="chart_bar",
                    z_index=20,
                )
            )
        for i, val in enumerate(vals):
            px, py = x_for(i), y_for(val)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_lmk_{si}_{i}",
                    kind="ellipse",
                    rect=Rect(px - 3.0, py - 3.0, 6.0, 6.0),
                    fill=col,
                    stroke=tokens.bg_light,
                    stroke_width=0.75,
                    role="chart_bar",
                    z_index=24,
                    allow_overlap=True,
                )
            )
            if i in (0, len(vals) - 1) or len(vals) <= 6:
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_ldl_{si}_{i}",
                        kind="textbox",
                        rect=Rect(px - 18.0, max(plot_rect.y, py - 15.0), 36.0, 12.0),
                        paragraphs=[
                            Paragraph.simple(
                                format_value(val, prefix=value_prefix, suffix=value_suffix, decimals=decimals),
                                font_family=tokens.body_font,
                                font_size=7.5,
                                bold=bool(ser.get("focal") or si == 0),
                                color=col if (ser.get("focal") or si == 0) else tokens.text_secondary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="bottom",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=26,
                        allow_overlap=True,
                    )
                )

    # X-axis category labels
    slot_w = area.w / max(1, n_cat - 1) if n_cat > 1 else area.w
    for ci, cat in enumerate(categories):
        px = x_for(ci)
        lw = min(slot_w * 0.95, 58.0)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_lcat_{ci}",
                kind="textbox",
                rect=Rect(max(plot_rect.x, min(plot_rect.right - lw, px - lw / 2.0)), area.bottom + 4.0, lw, 18.0),
                paragraphs=[
                    Paragraph.simple(
                        str(cat),
                        font_family=tokens.body_font,
                        font_size=8.0,
                        color=tokens.text_secondary,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )
    return elems


def _vector_donut_chart(
    prefix_id: str,
    donut_rect: Rect,
    segments: list[dict[str, Any]],
    colors: list[str],
    center_kpi: dict[str, Any] | None,
    tokens: DesignTokens,
) -> list[ShapeIR]:
    """Render clean vector donut ring + center KPI (for Google Slides)."""
    elems: list[ShapeIR] = []
    diameter = min(donut_rect.w, donut_rect.h) * 0.88
    cx = donut_rect.cx
    cy = donut_rect.cy
    outer = Rect(cx - diameter / 2.0, cy - diameter / 2.0, diameter, diameter)
    total = sum(max(0.0, float(s.get("value", 0.0))) for s in segments) or 1.0
    angle = 0.0
    for idx, seg in enumerate(segments):
        val = max(0.0, float(seg.get("value", 0.0)))
        sweep = (val / total) * 360.0
        if sweep < 0.5:
            continue
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_dwedge_{idx}",
                kind="pie",
                rect=outer,
                fill=colors[idx % len(colors)],
                stroke=tokens.bg_light,
                stroke_width=1.5,
                start_angle=angle,
                sweep_angle=sweep,
                role="chart_bar",
                z_index=18,
                allow_overlap=True,
            )
        )
        angle += sweep
    hole_d = diameter * 0.56
    hole = Rect(cx - hole_d / 2.0, cy - hole_d / 2.0, hole_d, hole_d)
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_dhole",
            kind="ellipse",
            rect=hole,
            fill=tokens.bg_light,
            role="chart_bar",
            z_index=22,
            allow_overlap=True,
        )
    )
    if center_kpi:
        elems.extend(_build_donut_center_kpi(prefix_id, hole, center_kpi, tokens))
    return elems


def _build_donut_center_kpi(
    prefix_id: str,
    hole_rect: Rect,
    center_kpi: dict[str, Any],
    tokens: DesignTokens,
) -> list[ShapeIR]:
    """Build centered KPI value + label inside a donut hole."""
    val = str(center_kpi.get("value", ""))
    lbl = str(center_kpi.get("label", ""))
    paras = [
        Paragraph.simple(
            val,
            font_family=tokens.display_font,
            font_size=min(24.0, max(14.0, hole_rect.w * 0.22)),
            bold=True,
            color=tokens.text_primary,
            align="center",
            space_after=1.0,
        )
    ]
    if lbl:
        paras.append(
            Paragraph.simple(
                lbl,
                font_family=tokens.body_font,
                font_size=8.5,
                color=tokens.text_secondary,
                align="center",
                space_after=0.0,
            )
        )
    return [
        ShapeIR(
            id=f"{prefix_id}_donut_kpi",
            kind="textbox",
            rect=hole_rect.inset(4.0, 4.0, 4.0, 4.0),
            paragraphs=paras,
            valign="middle",
            padding=(1.0, 1.0, 1.0, 1.0),
            role="chart_label",
            z_index=30,
            allow_overlap=True,
        )
    ]


# ---------------------------------------------------------------------------
# 3 Precision Vector Consulting Charts (Waterfall, Marimekko, Scatter Quadrant)
# ---------------------------------------------------------------------------


def _build_waterfall(
    prefix_id: str,
    rect: Rect,
    spec: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    """Precision coordinate-computed Waterfall / Bridge chart."""
    elems: list[SlideElement] = []
    steps: list[dict[str, Any]] = spec.get("steps", [])
    if not steps:
        return elems

    prefix = str(spec.get("value_prefix", ""))
    suffix = str(spec.get("value_suffix", ""))
    decimals = int(spec.get("decimals", 0))
    delta_bracket = spec.get("delta_bracket")

    # Compute running bar intervals (start, end, bar_type, display_val)
    computed: list[dict[str, Any]] = []
    running = 0.0
    for idx, st in enumerate(steps):
        raw_val = float(st.get("value", 0.0))
        stype = str(st.get("type", "total" if idx == 0 else "delta")).lower()
        if stype in ("total", "start", "end"):
            if idx == 0:
                running = raw_val
                computed.append({"label": st.get("label", ""), "y0": 0.0, "y1": running, "val": running, "type": "total"})
            else:
                target = raw_val if "value" in st and st["value"] is not None else running
                running = target
                computed.append({"label": st.get("label", ""), "y0": 0.0, "y1": running, "val": running, "type": "total"})
        elif stype == "subtotal":
            target = raw_val if "value" in st and st["value"] is not None and raw_val != 0 else running
            running = target
            computed.append({"label": st.get("label", ""), "y0": 0.0, "y1": running, "val": running, "type": "subtotal"})
        else:
            prev = running
            running = prev + raw_val
            computed.append(
                {
                    "label": st.get("label", ""),
                    "y0": prev,
                    "y1": running,
                    "val": raw_val,
                    "type": "positive" if raw_val >= 0 else "negative",
                }
            )

    all_y = [0.0] + [c["y0"] for c in computed] + [c["y1"] for c in computed]
    min_y = min(all_y)
    max_y = max(all_y)
    span = max(1e-6, max_y - min_y)
    pad_top_val = span * 0.14
    pad_bot_val = span * 0.10 if min_y < 0 else 0.0
    axis_min = min_y - pad_bot_val
    axis_max = max_y + pad_top_val

    # Legend strip at top
    leg_h = 16.0
    legend_items = [
        ("Total / Subtotal", tokens.wf_total),
        ("Increase (+)", tokens.wf_positive),
        ("Decrease (-)", tokens.wf_negative),
    ]
    elems.extend(_build_inline_legend(prefix_id, Rect(rect.x, rect.y, rect.w, leg_h), legend_items, tokens))

    bracket_h = 26.0 if delta_bracket else 0.0
    cat_label_h = 34.0
    plot = Rect(
        rect.x + 8.0,
        rect.y + leg_h + bracket_h + 14.0,
        max(60.0, rect.w - 16.0),
        max(60.0, rect.h - leg_h - bracket_h - cat_label_h - 18.0),
    )

    def y_px(v: float) -> float:
        return plot.bottom - ((v - axis_min) / max(1e-6, axis_max - axis_min)) * plot.h

    zero_y = y_px(0.0)
    # Zero baseline axis
    elems.append(
        LineIR(
            id=f"{prefix_id}_wf_zero",
            x1=plot.x,
            y1=zero_y,
            x2=plot.right,
            y2=zero_y,
            color=tokens.rule_axis,
            width=0.9,
            role="chart_axis",
            z_index=22,
        )
    )

    n = len(computed)
    slot_w = plot.w / max(1, n)
    bar_w = min(68.0, slot_w * 0.58)
    bar_tops: list[tuple[float, float]] = []

    for idx, c in enumerate(computed):
        cx = plot.x + (idx + 0.5) * slot_w
        bx = cx - bar_w / 2.0
        top_v = max(c["y0"], c["y1"])
        bot_v = min(c["y0"], c["y1"])
        by_top = y_px(top_v)
        by_bot = y_px(bot_v)
        bh = max(3.0, by_bot - by_top)
        bar_tops.append((cx, by_top))

        color_map = {
            "total": tokens.wf_total,
            "subtotal": tokens.wf_subtotal,
            "positive": tokens.wf_positive,
            "negative": tokens.wf_negative,
        }
        fill = color_map[c["type"]]
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_wf_bar_{idx}",
                kind="rect",
                rect=Rect(bx, by_top, bar_w, bh),
                fill=fill,
                role="chart_bar",
                z_index=18,
                allow_overlap=True,
            )
        )

        # Connector line to next bar
        if idx < n - 1:
            end_level = c["y1"]
            conn_y = y_px(end_level)
            next_cx = plot.x + (idx + 1.5) * slot_w
            next_bx = next_cx - bar_w / 2.0
            elems.append(
                LineIR(
                    id=f"{prefix_id}_wf_conn_{idx}",
                    x1=bx + bar_w,
                    y1=conn_y,
                    x2=next_bx,
                    y2=conn_y,
                    color=tokens.wf_connector,
                    width=0.75,
                    dash="dash",
                    role="connector",
                    z_index=16,
                )
            )

        # Direct value label above positive/total bars, below negative bars (or above if near bottom)
        is_delta = c["type"] in ("positive", "negative")
        lbl = format_value(c["val"], prefix=prefix, suffix=suffix, decimals=decimals, signed=is_delta)
        lbl_color = tokens.wf_negative if c["type"] == "negative" else tokens.text_primary
        if c["type"] == "negative" and (by_bot + 15.0 < plot.bottom):
            ly = by_bot + 2.0
            va = "top"
        else:
            ly = max(rect.y + leg_h + 2.0, by_top - 15.0)
            va = "bottom"
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_wf_dl_{idx}",
                kind="textbox",
                rect=Rect(cx - slot_w * 0.48, ly, slot_w * 0.96, 14.0),
                paragraphs=[
                    Paragraph.simple(
                        lbl,
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=lbl_color,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign=va,
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=26,
                allow_overlap=True,
            )
        )

        # Wrapped X-axis step label
        max_chars = max(9, int(slot_w / 5.0))
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_wf_cat_{idx}",
                kind="textbox",
                rect=Rect(plot.x + idx * slot_w + 1.0, plot.bottom + 4.0, slot_w - 2.0, cat_label_h - 4.0),
                paragraphs=[
                    Paragraph.simple(
                        wrap_label(str(c["label"]), max_chars=max_chars),
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=c["type"] in ("total", "subtotal"),
                        color=tokens.text_primary if c["type"] in ("total", "subtotal") else tokens.text_secondary,
                        align="center",
                        space_after=0.0,
                        line_spacing=1.08,
                    )
                ],
                valign="top",
                padding=(1.0, 0.0, 1.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )

    # Optional overall delta bracket
    if isinstance(delta_bracket, dict) and bar_tops:
        fi = max(0, min(n - 1, int(delta_bracket.get("from_index", 0))))
        ti = max(0, min(n - 1, int(delta_bracket.get("to_index", n - 1))))
        blabel = str(delta_bracket.get("label", ""))
        if blabel and fi != ti:
            sx, sy = bar_tops[fi]
            ex, ey = bar_tops[ti]
            rail_y = rect.y + leg_h + 12.0
            elems.extend(_build_cagr_bridge(prefix_id, sx, sy - 16.0, ex, ey - 16.0, rail_y, blabel, tokens))

    return elems


def _build_marimekko(
    prefix_id: str,
    rect: Rect,
    spec: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    """Precision coordinate-computed Marimekko (variable-width 100%-stacked) chart."""
    elems: list[SlideElement] = []
    columns: list[dict[str, Any]] = spec.get("columns", [])
    if not columns:
        return elems

    # Build consistent segment name -> color mapping
    seg_colors_override: dict[str, str] = spec.get("segment_colors", {})
    seg_order: list[str] = []
    seg_focal: dict[str, bool] = {}
    for col in columns:
        for seg in col.get("segments", []):
            sname = str(seg.get("name", ""))
            if sname and sname not in seg_order:
                seg_order.append(sname)
            if seg.get("focal"):
                seg_focal[sname] = True
            if seg.get("color") and sname not in seg_colors_override:
                seg_colors_override[sname] = seg["color"]

    palette = tokens.chart_sequential
    seg_color_map: dict[str, str] = {}
    for idx, sname in enumerate(seg_order):
        if sname in seg_colors_override:
            seg_color_map[sname] = tokens.resolve_color(seg_colors_override[sname])
        elif seg_focal.get(sname):
            seg_color_map[sname] = tokens.chart_focal
        else:
            seg_color_map[sname] = palette[idx % len(palette)]

    # Top legend
    leg_h = 18.0
    legend_items = [(sn, seg_color_map[sn]) for sn in seg_order]
    elems.extend(_build_inline_legend(prefix_id, Rect(rect.x, rect.y, rect.w, leg_h), legend_items, tokens))

    top_totals_h = 20.0
    bot_labels_h = 34.0
    left_axis_w = 28.0
    plot = Rect(
        rect.x + left_axis_w,
        rect.y + leg_h + top_totals_h + 2.0,
        max(60.0, rect.w - left_axis_w - 6.0),
        max(60.0, rect.h - leg_h - top_totals_h - bot_labels_h - 4.0),
    )

    # Y-axis 0% / 50% / 100% ticks
    for pct in (0, 50, 100):
        ty = plot.bottom - (pct / 100.0) * plot.h
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_mk_yt_{pct}",
                kind="textbox",
                rect=Rect(rect.x, ty - 7.0, left_axis_w - 4.0, 14.0),
                paragraphs=[
                    Paragraph.simple(
                        f"{pct}%",
                        font_family=tokens.body_font,
                        font_size=7.5,
                        color=tokens.text_muted,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )

    total_width_val = sum(max(0.01, float(c.get("width_value", 1.0))) for c in columns)
    col_gap = 2.0
    avail_w = plot.w - col_gap * max(0, len(columns) - 1)
    cur_x = plot.x

    for ci, col in enumerate(columns):
        wv = max(0.01, float(col.get("width_value", 1.0)))
        share_pct = (wv / total_width_val) * 100.0
        cw = (wv / total_width_val) * avail_w
        segs = col.get("segments", [])
        seg_sum = sum(max(0.0, float(s.get("value", 0.0))) for s in segs) or 1.0

        # Column total across top
        tot_lbl = str(col.get("total_label") or format_value(wv, prefix=str(spec.get("value_prefix", "")), suffix=str(spec.get("value_suffix", ""))))
        if cw >= 24.0:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_mk_top_{ci}",
                    kind="textbox",
                    rect=Rect(cur_x - 4.0, plot.y - top_totals_h, cw + 8.0, top_totals_h - 2.0),
                    paragraphs=[
                        Paragraph.simple(
                            tot_lbl,
                            font_family=tokens.body_font,
                            font_size=8.5,
                            bold=True,
                            color=tokens.text_primary,
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="bottom",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="chart_label",
                    z_index=24,
                    allow_overlap=True,
                )
            )

        # Stack segments from bottom up (first segment at bottom)
        cur_bottom = plot.bottom
        for si, seg in enumerate(segs):
            sv = max(0.0, float(seg.get("value", 0.0)))
            pct = (sv / seg_sum) * 100.0
            sh = (sv / seg_sum) * plot.h
            if sh < 0.8:
                continue
            sy = cur_bottom - sh
            sname = str(seg.get("name", ""))
            fill = seg_color_map.get(sname, tokens.chart_muted)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_mk_seg_{ci}_{si}",
                    kind="rect",
                    rect=Rect(cur_x, sy, cw, sh),
                    fill=fill,
                    stroke=tokens.bg_light,
                    stroke_width=0.75,
                    role="chart_bar",
                    z_index=18,
                    allow_overlap=True,
                )
            )
            # In-segment label only when segment is wide and tall enough (zero overflow!)
            if sh >= 16.0 and cw >= 26.0:
                fg = contrast_text_color(fill)
                dl = f"{pct:.0f}%"
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_mk_dl_{ci}_{si}",
                        kind="textbox",
                        rect=Rect(cur_x + 1.0, sy, cw - 2.0, sh),
                        paragraphs=[
                            Paragraph.simple(
                                dl,
                                font_family=tokens.body_font,
                                font_size=8.0 if cw >= 42.0 else 7.0,
                                bold=bool(seg.get("focal")),
                                color=fg,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(1.0, 0.0, 1.0, 0.0),
                        role="chart_label",
                        z_index=24,
                        allow_overlap=True,
                    )
                )
            cur_bottom = sy

        # Bottom category label + share %
        cat_txt = f"{col.get('label', '')}\n({share_pct:.0f}%)"
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_mk_cat_{ci}",
                kind="textbox",
                rect=Rect(cur_x - 2.0, plot.bottom + 3.0, cw + 4.0, bot_labels_h - 3.0),
                paragraphs=[
                    Paragraph.simple(
                        cat_txt if cw >= 46.0 else f"{col.get('label', '')[:10]}\n{share_pct:.0f}%",
                        font_family=tokens.body_font,
                        font_size=7.5 if cw < 56.0 else 8.0,
                        bold=True,
                        color=tokens.text_primary,
                        align="center",
                        space_after=0.0,
                        line_spacing=1.08,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chart_label",
                z_index=24,
                allow_overlap=True,
            )
        )
        cur_x += cw + col_gap

    # Baseline axis
    elems.append(
        LineIR(
            id=f"{prefix_id}_mk_base",
            x1=plot.x,
            y1=plot.bottom,
            x2=plot.right,
            y2=plot.bottom,
            color=tokens.rule_axis,
            width=0.9,
            role="chart_axis",
            z_index=22,
        )
    )
    return elems


def _build_scatter_quadrant(
    prefix_id: str,
    rect: Rect,
    spec: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    """Precision coordinate-computed Scatter / Bubble Quadrant chart with collision-avoiding labels."""
    elems: list[SlideElement] = []
    points: list[dict[str, Any]] = spec.get("points", [])
    if not points:
        return elems

    xs = [float(p.get("x", 0.0)) for p in points]
    ys = [float(p.get("y", 0.0)) for p in points]
    sizes = [max(0.2, float(p.get("size", 1.0))) for p in points]

    x_range = spec.get("x_range")
    y_range = spec.get("y_range")
    if isinstance(x_range, list) and len(x_range) == 2:
        xmin, xmax = float(x_range[0]), float(x_range[1])
    else:
        xspan = max(1.0, max(xs) - min(xs))
        xmin, xmax = min(xs) - xspan * 0.14, max(xs) + xspan * 0.14
    if isinstance(y_range, list) and len(y_range) == 2:
        ymin, ymax = float(y_range[0]), float(y_range[1])
    else:
        yspan = max(1.0, max(ys) - min(ys))
        ymin, ymax = min(ys) - yspan * 0.16, max(ys) + yspan * 0.16

    x_med = float(spec["x_median"]) if spec.get("x_median") is not None else (xmin + xmax) / 2.0
    y_med = float(spec["y_median"]) if spec.get("y_median") is not None else (ymin + ymax) / 2.0

    y_axis_w = 34.0
    x_axis_h = 28.0
    plot = Rect(
        rect.x + y_axis_w,
        rect.y + 6.0,
        max(80.0, rect.w - y_axis_w - 8.0),
        max(80.0, rect.h - x_axis_h - 8.0),
    )

    def px(v: float) -> float:
        return plot.x + max(0.03, min(0.97, (v - xmin) / max(1e-6, xmax - xmin))) * plot.w

    def py(v: float) -> float:
        return plot.bottom - max(0.04, min(0.96, (v - ymin) / max(1e-6, ymax - ymin))) * plot.h

    mx = px(x_med)
    my = py(y_med)

    # Outer plot box + subtle focal top-right quadrant shading
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_sq_frame",
            kind="rect",
            rect=plot,
            fill=tokens.bg_light,
            stroke=tokens.card_border,
            stroke_width=0.75,
            role="container",
            z_index=10,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_sq_tr_tint",
            kind="rect",
            rect=Rect(mx, plot.y + 0.5, plot.right - mx - 0.5, my - plot.y - 0.5),
            fill=tokens.surface_tint,
            role="background",
            z_index=11,
            allow_overlap=True,
        )
    )

    # Dashed median reference lines
    elems.append(
        LineIR(
            id=f"{prefix_id}_sq_mx",
            x1=mx,
            y1=plot.y,
            x2=mx,
            y2=plot.bottom,
            color=tokens.rule_axis,
            width=0.8,
            dash="dash",
            role="chart_grid",
            z_index=14,
        )
    )
    elems.append(
        LineIR(
            id=f"{prefix_id}_sq_my",
            x1=plot.x,
            y1=my,
            x2=plot.right,
            y2=my,
            color=tokens.rule_axis,
            width=0.8,
            dash="dash",
            role="chart_grid",
            z_index=14,
        )
    )

    # 4 corner quadrant titles
    qlabels = spec.get("quadrant_labels", {})
    q_specs = [
        ("top_left", Rect(plot.x + 6.0, plot.y + 4.0, max(60.0, mx - plot.x - 12.0), 16.0), "left", tokens.text_muted),
        ("top_right", Rect(mx + 6.0, plot.y + 4.0, max(60.0, plot.right - mx - 12.0), 16.0), "right", tokens.accent_blue),
        ("bottom_left", Rect(plot.x + 6.0, plot.bottom - 20.0, max(60.0, mx - plot.x - 12.0), 16.0), "left", tokens.text_muted),
        ("bottom_right", Rect(mx + 6.0, plot.bottom - 20.0, max(60.0, plot.right - mx - 12.0), 16.0), "right", tokens.text_secondary),
    ]
    occupied_rects: list[Rect] = []
    for key, qrect, qalign, qcolor in q_specs:
        txt = str(qlabels.get(key, ""))
        if txt:
            occupied_rects.append(qrect)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_sq_q_{key}",
                    kind="textbox",
                    rect=qrect,
                    paragraphs=[
                        Paragraph.simple(
                            txt.upper(),
                            font_family=tokens.body_font,
                            font_size=7.5,
                            bold=True,
                            color=qcolor,
                            align=qalign,
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="chart_label",
                    z_index=18,
                    allow_overlap=True,
                )
            )

    # Bubbles first (compute radii)
    max_sz = max(sizes)
    min_sz = min(sizes)
    bubble_meta: list[tuple[int, float, float, float, dict[str, Any]]] = []
    for idx, p in enumerate(points):
        bx = px(float(p.get("x", 0.0)))
        by = py(float(p.get("y", 0.0)))
        sz = max(0.2, float(p.get("size", 1.0)))
        if max_sz > min_sz:
            r = 6.5 + ((math.sqrt(sz) - math.sqrt(min_sz)) / max(1e-6, math.sqrt(max_sz) - math.sqrt(min_sz))) * 11.5
        else:
            r = 9.0
        # Keep bubble inside plot
        bx = max(plot.x + r + 2.0, min(plot.right - r - 2.0, bx))
        by = max(plot.y + r + 2.0, min(plot.bottom - r - 2.0, by))
        is_focal = bool(p.get("focal"))
        col = tokens.resolve_color(p.get("color"), tokens.chart_focal if is_focal else tokens.chart_muted_2)
        brect = Rect(bx - r, by - r, 2.0 * r, 2.0 * r)
        occupied_rects.append(brect)
        bubble_meta.append((idx, bx, by, r, p))
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_sq_pt_{idx}",
                kind="ellipse",
                rect=brect,
                fill=col,
                stroke=tokens.accent_navy if is_focal else tokens.bg_light,
                stroke_width=1.25 if is_focal else 0.75,
                role="chart_bar",
                z_index=22 if is_focal else 20,
                allow_overlap=True,
            )
        )

    # Collision-avoiding bubble labels
    for idx, bx, by, r, p in bubble_meta:
        lbl = str(p.get("label", ""))
        if not lbl:
            continue
        is_focal = bool(p.get("focal"))
        lw = min(110.0, max(36.0, estimate_text_width_pt(lbl, 8.0, tokens.body_font, bold=is_focal) + 8.0))
        lh = 13.0
        candidates = [
            Rect(bx + r + 3.0, by - lh / 2.0, lw, lh),  # right
            Rect(bx - r - 3.0 - lw, by - lh / 2.0, lw, lh),  # left
            Rect(bx - lw / 2.0, by - r - lh - 2.0, lw, lh),  # top
            Rect(bx - lw / 2.0, by + r + 2.0, lw, lh),  # bottom
            Rect(bx + r + 2.0, by - r - lh, lw, lh),  # top-right
            Rect(bx - r - 2.0 - lw, by - r - lh, lw, lh),  # top-left
            Rect(bx + r + 2.0, by + r, lw, lh),  # bottom-right
            Rect(bx - r - 2.0 - lw, by + r, lw, lh),  # bottom-left
        ]
        best_rect = candidates[0]
        best_score = float("inf")
        for cand in candidates:
            clamped = Rect(
                max(plot.x + 2.0, min(plot.right - lw - 2.0, cand.x)),
                max(plot.y + 2.0, min(plot.bottom - lh - 2.0, cand.y)),
                lw,
                lh,
            )
            overlap_pen = sum(clamped.intersection_area(o) for o in occupied_rects)
            shift_pen = abs(clamped.x - cand.x) + abs(clamped.y - cand.y)
            score = overlap_pen * 10.0 + shift_pen
            if score < best_score:
                best_score = score
                best_rect = clamped
        occupied_rects.append(best_rect)
        align = "left" if best_rect.cx >= bx else "right"
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_sq_lbl_{idx}",
                kind="textbox",
                rect=best_rect,
                paragraphs=[
                    Paragraph.simple(
                        lbl,
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=is_focal,
                        color=tokens.text_primary if is_focal else tokens.text_secondary,
                        align=align,
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(1.0, 0.0, 1.0, 0.0),
                role="chart_label",
                z_index=28,
                allow_overlap=True,
            )
        )

    # X-axis & Y-axis labels
    x_label = str(spec.get("x_label", "X Axis"))
    y_label = str(spec.get("y_label", "Y Axis"))
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_sq_xlabel",
            kind="textbox",
            rect=Rect(plot.x, plot.bottom + 6.0, plot.w, 16.0),
            paragraphs=[
                Paragraph.simple(
                    f"{x_label}  ->",
                    font_family=tokens.body_font,
                    font_size=8.5,
                    bold=True,
                    color=tokens.text_primary,
                    align="center",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="chart_label",
            z_index=24,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_sq_ylabel",
            kind="textbox",
            rect=Rect(rect.x, plot.y + plot.h * 0.25, y_axis_w - 4.0, plot.h * 0.5),
            paragraphs=[
                Paragraph.simple(
                    y_label,
                    font_family=tokens.body_font,
                    font_size=8.0,
                    bold=True,
                    color=tokens.text_primary,
                    align="center",
                    space_after=0.0,
                    line_spacing=1.1,
                )
            ],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="chart_label",
            z_index=24,
            allow_overlap=True,
        )
    )
    return elems


# ---------------------------------------------------------------------------
# Unified public entry point for all 9 chart types
# ---------------------------------------------------------------------------


def build_chart_elements(
    prefix_id: str,
    rect: Rect,
    chart_spec: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    """Compile any of the 9 consulting chart types into SlideElements."""
    ctype = str(chart_spec.get("type", "clustered_column")).lower().strip()
    elems: list[SlideElement] = []

    # Optional inline chart title (useful when chart is nested in multi_column / kpi_metric_callouts)
    inner = rect
    inline_title = chart_spec.get("title")
    inline_unit = chart_spec.get("unit")
    if inline_title:
        title_h = 26.0 if inline_unit else 17.0
        paras = [
            Paragraph.simple(
                str(inline_title),
                font_family=tokens.body_font,
                font_size=10.5,
                bold=True,
                color=tokens.text_primary,
                space_after=1.0,
            )
        ]
        if inline_unit:
            paras.append(
                Paragraph.simple(
                    str(inline_unit),
                    font_family=tokens.body_font,
                    font_size=8.0,
                    color=tokens.text_muted,
                    space_after=0.0,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ctitle",
                kind="textbox",
                rect=Rect(rect.x, rect.y, rect.w, title_h),
                paragraphs=paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=24,
                allow_overlap=True,
            )
        )
        inner = Rect(rect.x, rect.y + title_h + 4.0, rect.w, max(60.0, rect.h - title_h - 4.0))

    # 3 Precision vector charts
    if ctype == "waterfall":
        elems.extend(_build_waterfall(prefix_id, inner, chart_spec, tokens))
        return elems
    if ctype == "marimekko":
        elems.extend(_build_marimekko(prefix_id, inner, chart_spec, tokens))
        return elems
    if ctype == "scatter_quadrant":
        elems.extend(_build_scatter_quadrant(prefix_id, inner, chart_spec, tokens))
        return elems

    # 6 Native editable PPTX charts + vector Google Slides companions
    value_prefix = str(chart_spec.get("value_prefix", ""))
    value_suffix = str(chart_spec.get("value_suffix", ""))
    decimals = int(chart_spec.get("decimals", 0))
    num_fmt = str(chart_spec.get("number_format") or _default_num_fmt(value_prefix, value_suffix, decimals, ctype))

    if ctype == "donut":
        segments: list[dict[str, Any]] = chart_spec.get("segments", [])
        if not segments and chart_spec.get("categories") and chart_spec.get("series"):
            cats = chart_spec["categories"]
            vals = chart_spec["series"][0].get("values", [])
            segments = [{"label": c, "value": v} for c, v in zip(cats, vals, strict=False)]
        colors = _resolve_series_colors(segments, tokens)
        center_kpi = chart_spec.get("center_kpi")
        # Split inner into square-ish donut area on left + crisp legend list on right
        leg_w = min(195.0, inner.w * 0.42)
        donut_area = Rect(inner.x, inner.y, max(100.0, inner.w - leg_w - 10.0), inner.h)
        leg_area = Rect(donut_area.right + 10.0, inner.y + 12.0, leg_w, max(60.0, inner.h - 24.0))

        # Build right-hand consulting legend (shared by PPTX & Google Slides!)
        total = sum(max(0.0, float(s.get("value", 0.0))) for s in segments) or 1.0
        row_h = min(30.0, leg_area.h / max(1, len(segments)))
        start_y = leg_area.cy - (row_h * len(segments)) / 2.0
        for idx, seg in enumerate(segments):
            ry = start_y + idx * row_h
            val = float(seg.get("value", 0.0))
            pct = (val / total) * 100.0
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_dleg_sw_{idx}",
                    kind="rect",
                    rect=Rect(leg_area.x, ry + (row_h - 10.0) / 2.0, 10.0, 10.0),
                    fill=colors[idx],
                    role="legend",
                    z_index=25,
                    allow_overlap=True,
                )
            )
            val_txt = f"{pct:.0f}%"
            if value_prefix or value_suffix:
                val_txt = f"{format_value(val, prefix=value_prefix, suffix=value_suffix, decimals=decimals)} ({pct:.0f}%)"
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_dleg_tx_{idx}",
                    kind="textbox",
                    rect=Rect(leg_area.x + 16.0, ry, leg_area.w - 16.0, row_h),
                    paragraphs=[
                        Paragraph(
                            runs=[
                                TextRun(
                                    text=f"{seg.get('label', '')}  ",
                                    font_family=tokens.body_font,
                                    font_size=9.5,
                                    bold=bool(seg.get("focal")),
                                    color=tokens.text_primary if seg.get("focal") else tokens.text_body,
                                ),
                                TextRun(
                                    text=val_txt,
                                    font_family=tokens.body_font,
                                    font_size=9.5,
                                    bold=True,
                                    color=colors[idx] if seg.get("focal") else tokens.text_secondary,
                                ),
                            ],
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="legend",
                    z_index=25,
                    allow_overlap=True,
                )
            )

        # Center KPI overlay for PPTX
        diameter = min(donut_area.w, donut_area.h) * 0.84
        hole_d = diameter * 0.50
        hole_rect = Rect(donut_area.cx - hole_d / 2.0, donut_area.cy - hole_d / 2.0, hole_d, hole_d)
        pptx_overlays: list[ShapeIR | LineIR] = []
        if center_kpi:
            pptx_overlays.extend(_build_donut_center_kpi(prefix_id, hole_rect, center_kpi, tokens))

        gslides_elems = _vector_donut_chart(prefix_id, donut_area, segments, colors, center_kpi, tokens)
        elems.append(
            NativePptxChartIR(
                id=f"{prefix_id}_native_donut",
                rect=donut_area,
                chart_type="donut",
                categories=[str(s.get("label", "")) for s in segments],
                series=[
                    {
                        "name": "Share",
                        "values": [float(s.get("value", 0.0)) for s in segments],
                        "colors": colors,
                    }
                ],
                number_format="0%",
                value_prefix=value_prefix,
                value_suffix=value_suffix,
                decimals=decimals,
                show_legend=False,
                show_data_labels=False,
                pptx_overlays=pptx_overlays,
                gslides_elements=gslides_elems,
                role="chart",
                z_index=15,
            )
        )
        return elems

    # Column, Stacked Column, 100% Stacked Column, Horizontal Bar, Line
    categories = [str(c) for c in chart_spec.get("categories", [])]
    raw_series: list[dict[str, Any]] = chart_spec.get("series", [])
    is_stacked = ctype in ("stacked_column", "100_stacked_column")
    colors = _resolve_series_colors(raw_series, tokens, is_stacked=is_stacked)
    enriched_series = [
        {
            "name": str(s.get("name", f"Series {i + 1}")),
            "values": [float(v) for v in s.get("values", [])],
            "color": colors[i],
            "focal": bool(s.get("focal")),
            "dashed": bool(s.get("dashed")),
        }
        for i, s in enumerate(raw_series)
    ]

    show_legend = bool(chart_spec.get("show_legend", len(enriched_series) > 1))
    chart_rect = inner
    if show_legend and enriched_series:
        leg_h = 18.0
        leg_items = [(s["name"], s["color"]) for s in enriched_series]
        elems.extend(_build_inline_legend(prefix_id, Rect(inner.x, inner.y, inner.w, leg_h), leg_items, tokens))
        chart_rect = Rect(inner.x, inner.y + leg_h + 4.0, inner.w, max(60.0, inner.h - leg_h - 4.0))

    # Reserve headroom for CAGR bridge if present
    cagr = chart_spec.get("cagr_bridge")
    cagr_headroom = 32.0 if (isinstance(cagr, dict) and ctype in ("clustered_column", "stacked_column")) else 0.0
    if cagr_headroom > 0:
        chart_rect = Rect(chart_rect.x, chart_rect.y + cagr_headroom, chart_rect.w, max(60.0, chart_rect.h - cagr_headroom))

    pptx_overlays: list[ShapeIR | LineIR] = []
    gslides_elems: list[ShapeIR | LineIR] = []
    extra: dict[str, Any] = {}

    if ctype in ("clustered_column", "stacked_column", "100_stacked_column"):
        n_cat = max(1, len(categories))
        if ctype == "100_stacked_column":
            y_max = 100.0
            mode = "100_stacked"
        elif ctype == "stacked_column":
            col_sums = [
                sum(max(0.0, s["values"][ci]) if ci < len(s["values"]) else 0.0 for s in enriched_series)
                for ci in range(n_cat)
            ]
            raw_max = max(col_sums, default=10.0)
            y_max = _nice_ceiling(raw_max * 1.18)
            mode = "stacked"
            extra["column_totals"] = [
                format_value(v, prefix=value_prefix, suffix=value_suffix, decimals=decimals) for v in col_sums
            ]
            extra["show_totals"] = bool(chart_spec.get("show_totals", True))
        else:
            all_vals = [v for s in enriched_series for v in s["values"]]
            y_max = _nice_ceiling(max(all_vals, default=10.0) * 1.14)
            mode = "clustered"

        col_totals_custom = chart_spec.get("column_totals")
        if col_totals_custom:
            extra["column_totals"] = [str(x) for x in col_totals_custom]

        # Stacked column totals overlay on PPTX positioned directly above each bar's top
        if ctype == "stacked_column" and extra.get("show_totals", True):
            native_rect = chart_rect
            plot_l = native_rect.x + 14.0
            plot_w = max(40.0, native_rect.w - 28.0)
            slot_w = plot_w / n_cat
            # PowerPoint column plot area sits ~6% below top and ~26pt above bottom (category axis)
            plot_top = native_rect.y + native_rect.h * 0.05
            plot_bot = native_rect.bottom - 26.0
            plot_h = max(40.0, plot_bot - plot_top)
            for ci, (col_sum, tlabel) in enumerate(zip(col_sums, extra["column_totals"], strict=False)):
                cx = plot_l + (ci + 0.5) * slot_w
                bar_top_y = plot_bot - (col_sum / max(1e-6, y_max)) * plot_h
                lbl_y = max(native_rect.y, bar_top_y - 17.0)
                pptx_overlays.append(
                    ShapeIR(
                        id=f"{prefix_id}_st_tot_{ci}",
                        kind="textbox",
                        rect=Rect(cx - slot_w * 0.45, lbl_y, slot_w * 0.9, 15.0),
                        paragraphs=[
                            Paragraph.simple(
                                tlabel,
                                font_family=tokens.body_font,
                                font_size=8.5,
                                bold=True,
                                color=tokens.text_primary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="bottom",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=28,
                        allow_overlap=True,
                    )
                )
        elif ctype == "100_stacked_column" and col_totals_custom:
            tot_band_h = 16.0
            native_rect = Rect(chart_rect.x, chart_rect.y + tot_band_h, chart_rect.w, max(50.0, chart_rect.h - tot_band_h))
            plot_l = native_rect.x + 14.0
            plot_w = max(40.0, native_rect.w - 28.0)
            slot_w = plot_w / n_cat
            for ci, tlabel in enumerate(col_totals_custom):
                cx = plot_l + (ci + 0.5) * slot_w
                pptx_overlays.append(
                    ShapeIR(
                        id=f"{prefix_id}_p100_tot_{ci}",
                        kind="textbox",
                        rect=Rect(cx - slot_w * 0.45, chart_rect.y, slot_w * 0.9, tot_band_h),
                        paragraphs=[
                            Paragraph.simple(
                                str(tlabel),
                                font_family=tokens.body_font,
                                font_size=8.5,
                                bold=True,
                                color=tokens.text_primary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="bottom",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=28,
                        allow_overlap=True,
                    )
                )
        else:
            native_rect = chart_rect

        # CAGR bridge overlay (works cleanly on BOTH PPTX and Google Slides!)
        if isinstance(cagr, dict) and n_cat >= 2:
            fi = max(0, min(n_cat - 1, int(cagr.get("from_index", 0))))
            ti = max(0, min(n_cat - 1, int(cagr.get("to_index", n_cat - 1))))
            clabel = str(cagr.get("label", ""))
            if clabel and fi != ti:
                plot_l = native_rect.x + 14.0
                plot_w = max(40.0, native_rect.w - 28.0)
                slot_w = plot_w / n_cat
                sx = plot_l + (fi + 0.5) * slot_w
                ex = plot_l + (ti + 0.5) * slot_w
                rail_y = chart_rect.y - cagr_headroom + 12.0
                bridge = _build_cagr_bridge(prefix_id, sx, chart_rect.y - 2.0, ex, chart_rect.y - 2.0, rail_y, clabel, tokens)
                pptx_overlays.extend(bridge)
                gslides_elems.extend(bridge)

        gslides_elems.extend(
            _vector_column_chart(
                prefix_id,
                chart_rect,
                categories,
                enriched_series,
                colors,
                tokens,
                mode=mode,
                y_max=y_max,
                value_prefix=value_prefix,
                value_suffix=value_suffix,
                decimals=decimals,
                show_totals=bool(chart_spec.get("show_totals", ctype == "stacked_column")),
                column_totals=[str(x) for x in col_totals_custom] if col_totals_custom else None,
            )
        )
        elems.append(
            NativePptxChartIR(
                id=f"{prefix_id}_native_{ctype}",
                rect=native_rect,
                chart_type=ctype,
                categories=categories,
                series=enriched_series,
                number_format=num_fmt,
                value_prefix=value_prefix,
                value_suffix=value_suffix,
                decimals=decimals,
                show_legend=False,
                show_data_labels=True,
                y_min=0.0,
                y_max=y_max if ctype != "100_stacked_column" else 1.0,
                extra=extra,
                pptx_overlays=pptx_overlays,
                gslides_elements=gslides_elems,
                role="chart",
                z_index=15,
            )
        )
        return elems

    if ctype == "horizontal_bar":
        annotations = chart_spec.get("annotations")
        hl_indices = {int(i) for i in chart_spec.get("highlight_indices", [])}
        annot_w = 88.0 if isinstance(annotations, dict) and annotations.get("values") else 0.0
        plot_rect = Rect(chart_rect.x, chart_rect.y, max(80.0, chart_rect.w - annot_w - (8.0 if annot_w else 0.0)), chart_rect.h)

        # Build aligned right-hand annotation column (shared across PPTX & Google Slides!)
        if annot_w > 0:
            ann_x = plot_rect.right + 8.0
            ann_hdr = str(annotations.get("header", "Share / YoY"))
            ann_vals = [str(v) for v in annotations.get("values", [])]
            hdr_h = 18.0
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_ann_hdr",
                    kind="textbox",
                    rect=Rect(ann_x, plot_rect.y, annot_w, hdr_h),
                    paragraphs=[
                        Paragraph.simple(
                            ann_hdr,
                            font_family=tokens.body_font,
                            font_size=8.5,
                            bold=True,
                            color=tokens.text_primary,
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="chart_label",
                    z_index=26,
                    allow_overlap=True,
                )
            )
            elems.append(
                LineIR(
                    id=f"{prefix_id}_ann_rule",
                    x1=ann_x,
                    y1=plot_rect.y + hdr_h,
                    x2=ann_x + annot_w,
                    y2=plot_rect.y + hdr_h,
                    color=tokens.rule_header,
                    width=0.75,
                    role="connector",
                    z_index=24,
                )
            )
            body_top = plot_rect.y + hdr_h + 4.0
            body_h = max(40.0, plot_rect.h - hdr_h - 8.0)
            row_h = body_h / max(1, len(categories))
            for ci, aval in enumerate(ann_vals[: len(categories)]):
                ry = body_top + ci * row_h
                is_hl = ci in hl_indices
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_ann_val_{ci}",
                        kind="round_rect" if is_hl else "textbox",
                        rect=Rect(ann_x + 4.0, ry + (row_h - 18.0) / 2.0, annot_w - 8.0, min(18.0, row_h - 2.0)),
                        fill=tokens.surface_tint if is_hl else None,
                        paragraphs=[
                            Paragraph.simple(
                                aval,
                                font_family=tokens.body_font,
                                font_size=8.5,
                                bold=is_hl,
                                color=tokens.accent_blue if is_hl else tokens.text_secondary,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(2.0, 0.0, 2.0, 0.0),
                        role="badge" if is_hl else "chart_label",
                        z_index=26,
                        allow_overlap=True,
                    )
                )
            plot_rect = Rect(plot_rect.x, body_top - 4.0, plot_rect.w, body_h + 8.0)

        all_vals = [v for s in enriched_series for v in s["values"]]
        y_max = _nice_ceiling(max(all_vals, default=10.0) * 1.15)
        gslides_elems = _vector_horizontal_bar_chart(
            prefix_id,
            plot_rect,
            categories,
            enriched_series,
            colors,
            hl_indices,
            tokens,
            value_prefix=value_prefix,
            value_suffix=value_suffix,
            decimals=decimals,
        )
        elems.append(
            NativePptxChartIR(
                id=f"{prefix_id}_native_hbar",
                rect=plot_rect,
                chart_type="horizontal_bar",
                categories=categories,
                series=enriched_series,
                number_format=num_fmt,
                value_prefix=value_prefix,
                value_suffix=value_suffix,
                decimals=decimals,
                show_legend=False,
                show_data_labels=True,
                y_min=0.0,
                y_max=y_max,
                extra={"highlight_indices": sorted(hl_indices)},
                pptx_overlays=pptx_overlays,
                gslides_elements=gslides_elems,
                role="chart",
                z_index=15,
            )
        )
        return elems

    # Line chart
    all_vals = [v for s in enriched_series for v in s["values"]]
    raw_min = min(all_vals, default=0.0)
    raw_max = max(all_vals, default=10.0)
    y_min = 0.0 if raw_min >= 0 else raw_min * 1.15
    y_max = _nice_ceiling(raw_max * 1.15)
    fc_idx = chart_spec.get("forecast_start_index")
    if fc_idx is not None and len(categories) >= 2:
        fc_int = int(fc_idx)
        if 0 < fc_int < len(categories):
            # Subtle forecast zone banner across top-right of PPTX chart
            frac = fc_int / max(1, len(categories) - 1)
            fx = chart_rect.x + 36.0 + frac * max(40.0, chart_rect.w - 52.0)
            pptx_overlays.append(
                LineIR(
                    id=f"{prefix_id}_pptx_fc_line",
                    x1=fx,
                    y1=chart_rect.y + 8.0,
                    x2=fx,
                    y2=chart_rect.bottom - 24.0,
                    color=tokens.rule_axis,
                    width=0.75,
                    dash="dash",
                    role="connector",
                    z_index=24,
                )
            )
            pptx_overlays.append(
                ShapeIR(
                    id=f"{prefix_id}_pptx_fc_lbl",
                    kind="textbox",
                    rect=Rect(fx + 4.0, chart_rect.y + 6.0, min(68.0, chart_rect.right - fx - 4.0), 14.0),
                    paragraphs=[
                        Paragraph.simple(
                            "Forecast ->",
                            font_family=tokens.body_font,
                            font_size=8.0,
                            italic=True,
                            color=tokens.text_muted,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="chart_label",
                    z_index=28,
                    allow_overlap=True,
                )
            )

    gslides_elems = _vector_line_chart(
        prefix_id,
        chart_rect,
        categories,
        enriched_series,
        colors,
        tokens,
        y_min=y_min,
        y_max=y_max,
        forecast_start_index=int(fc_idx) if fc_idx is not None else None,
        value_prefix=value_prefix,
        value_suffix=value_suffix,
        decimals=decimals,
    )
    elems.append(
        NativePptxChartIR(
            id=f"{prefix_id}_native_line",
            rect=chart_rect,
            chart_type="line",
            categories=categories,
            series=enriched_series,
            number_format=num_fmt,
            value_prefix=value_prefix,
            value_suffix=value_suffix,
            decimals=decimals,
            show_legend=False,
            show_data_labels=bool(chart_spec.get("show_data_labels", True)),
            y_min=y_min,
            y_max=y_max,
            extra={"forecast_start_index": fc_idx},
            pptx_overlays=pptx_overlays,
            gslides_elements=gslides_elems,
            role="chart",
            z_index=15,
        )
    )
    return elems


def _default_num_fmt(prefix: str, suffix: str, decimals: int, ctype: str) -> str:
    if ctype == "100_stacked_column":
        return "0%"
    dec = ("." + "0" * decimals) if decimals > 0 else ""
    p = f'"{prefix}"' if prefix and prefix not in ("$",) else prefix
    # Always quote "%" as literal so raw percentages like 14.8 render as 14.8% (not 1,480.0%)
    s = f'"{suffix}"' if suffix else ""
    return f"{p}#,##0{dec}{s}"
