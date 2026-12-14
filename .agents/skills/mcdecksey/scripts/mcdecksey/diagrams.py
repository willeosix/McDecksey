"""All 6 corporate consulting diagram builders."""

from __future__ import annotations

from typing import Any

from .ir import (
    LineIR,
    Paragraph,
    Rect,
    ShapeIR,
    SlideElement,
    TextRun,
    estimate_text_width_pt,
    fit_font_size,
)
from .tokens import DesignTokens, blend_hex, contrast_text_color


# ---------------------------------------------------------------------------
# 1. Process Chevrons (interlocking pentagon/chevrons + aligned columns + enablers)
# ---------------------------------------------------------------------------


def build_process_chevrons(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    stages: list[dict[str, Any]] = content.get("stages", [])
    enablers: list[dict[str, Any]] = content.get("enablers", [])
    if not stages:
        return elems

    n = len(stages)
    seq = tokens.chart_sequential
    enabler_h = 34.0
    enabler_gap = 7.0
    total_enablers_h = (len(enablers) * enabler_h + max(0, len(enablers) - 1) * enabler_gap + 12.0) if enablers else 0.0

    chevron_h = 54.0
    col_gap = 8.0
    col_top = area.y + chevron_h + 10.0
    col_h = max(90.0, area.bottom - total_enablers_h - col_top)
    stage_w = (area.w - col_gap * (n - 1)) / n

    for idx, st in enumerate(stages):
        sx = area.x + idx * (stage_w + col_gap)
        fill = tokens.resolve_color(st.get("color"), seq[min(idx, len(seq) - 1)])
        fg = contrast_text_color(fill)
        num = str(st.get("number", f"0{idx + 1}"))
        title = str(st.get("title", f"Phase {idx + 1}"))
        duration = str(st.get("duration", ""))

        # Interlocking pentagon (first) / chevron (subsequent)
        kind = "pentagon" if idx == 0 else "chevron"
        num_color = tokens.accent_on_dark if fill in (tokens.accent_navy, tokens.accent_royal, tokens.bg_dark, "#051C2C", "#0A3161") else fg
        chev_paras = [
            Paragraph(
                runs=[
                    TextRun(text=f"{num}  ", font_family=tokens.body_font, font_size=9.5, bold=True, color=num_color),
                    TextRun(text=title, font_family=tokens.body_font, font_size=10.5, bold=True, color=fg),
                ],
                align="center",
                space_after=1.0,
            )
        ]
        if duration:
            chev_paras.append(
                Paragraph.simple(
                    duration,
                    font_family=tokens.body_font,
                    font_size=8.0,
                    color=tokens.text_inverse_muted if fg == "#FFFFFF" else tokens.text_secondary,
                    align="center",
                    space_after=0.0,
                )
            )

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_chev_{idx}",
                kind=kind,
                rect=Rect(sx, area.y, stage_w, chevron_h),
                fill=fill,
                paragraphs=chev_paras,
                valign="middle",
                padding=(12.0 if idx > 0 else 8.0, 4.0, 12.0, 4.0),
                role="container",
                z_index=18,
                allow_overlap=False,
            )
        )

        # Aligned activity card directly below chevron
        card_rect = Rect(sx, col_top, stage_w, col_h)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_col_bg_{idx}",
                kind="rect",
                rect=card_rect,
                fill=tokens.surface_subtle,
                stroke=tokens.card_border,
                stroke_width=tokens.card_border_pt,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        # Top color accent bar on card
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_col_bar_{idx}",
                kind="rect",
                rect=Rect(sx, col_top, stage_w, 3.0),
                fill=fill,
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )

        deliverable = str(st.get("deliverable", ""))
        deliv_h = 26.0 if deliverable else 0.0
        items = [str(it) for it in st.get("items", [])]
        body_rect = Rect(sx + 8.0, col_top + 10.0, stage_w - 16.0, max(30.0, col_h - 18.0 - deliv_h))
        font_sz = 9.0 if n <= 4 else 8.0
        if len(items) > 4:
            font_sz = min(font_sz, 8.0)

        item_paras = [
            Paragraph.simple(
                f"•  {it}",
                font_family=tokens.body_font,
                font_size=font_sz,
                color=tokens.text_body,
                align="left",
                space_after=5.0,
                line_spacing=1.18,
            )
            for it in items
        ]
        if item_paras:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_col_txt_{idx}",
                    kind="textbox",
                    rect=body_rect,
                    paragraphs=item_paras,
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )

        if deliverable:
            d_rect = Rect(sx + 8.0, card_rect.bottom - deliv_h - 4.0, stage_w - 16.0, deliv_h)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_col_del_{idx}",
                    kind="round_rect",
                    rect=d_rect,
                    fill=tokens.bg_light,
                    stroke=fill,
                    stroke_width=0.75,
                    paragraphs=[
                        Paragraph.simple(
                            f"Output: {deliverable}",
                            font_family=tokens.body_font,
                            font_size=7.5,
                            bold=True,
                            color=tokens.text_primary,
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(4.0, 2.0, 4.0, 2.0),
                    role="badge",
                    z_index=22,
                    allow_overlap=True,
                )
            )

    # Bottom spanning enabler bars
    if enablers:
        ey_start = area.bottom - (len(enablers) * enabler_h + max(0, len(enablers) - 1) * enabler_gap)
        for idx, en in enumerate(enablers):
            ey = ey_start + idx * (enabler_h + enabler_gap)
            efill = tokens.resolve_color(en.get("color"), tokens.accent_navy if idx == 0 else tokens.accent_royal)
            efg = contrast_text_color(efill)
            etitle = str(en.get("title", "Enabler"))
            edesc = str(en.get("description", ""))
            runs = [
                TextRun(text=f"{etitle}:  " if edesc else etitle, font_family=tokens.body_font, font_size=9.5, bold=True, color=efg)
            ]
            if edesc:
                runs.append(
                    TextRun(
                        text=edesc,
                        font_family=tokens.body_font,
                        font_size=9.0,
                        color=tokens.text_inverse_muted if efg == "#FFFFFF" else tokens.text_secondary,
                    )
                )
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_enab_{idx}",
                    kind="rect",
                    rect=Rect(area.x, ey, area.w, enabler_h),
                    fill=efill,
                    paragraphs=[Paragraph(runs=runs, align="left", space_after=0.0)],
                    valign="middle",
                    padding=(12.0, 3.0, 12.0, 3.0),
                    role="container",
                    z_index=18,
                    allow_overlap=False,
                )
            )

    return elems


# ---------------------------------------------------------------------------
# 2. MECE Issue / Driver Tree (2-4 depth levels, orthogonal elbow connectors)
# ---------------------------------------------------------------------------


def build_issue_tree(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    root = content.get("root")
    if not isinstance(root, dict):
        return elems

    level_headers: list[str] = [str(h) for h in content.get("level_headers", [])]

    # Measure tree depth and leaf counts
    def measure(node: dict[str, Any], depth: int = 0) -> tuple[int, int]:
        children = node.get("children") or []
        if not children:
            return (depth + 1, 1)
        max_d = depth + 1
        leaves = 0
        for ch in children:
            cd, cl = measure(ch, depth + 1)
            max_d = max(max_d, cd)
            leaves += cl
        return (max_d, max(1, leaves))

    max_depth, total_leaves = measure(root)
    max_depth = max(2, min(4, max_depth))

    hdr_h = 22.0 if level_headers else 0.0
    tree_area = Rect(area.x, area.y + hdr_h + (6.0 if hdr_h else 0.0), area.w, area.h - hdr_h - (6.0 if hdr_h else 0.0))

    conn_gap = 28.0
    # Slightly wider column for rightmost leaf nodes (often have metric badges)
    if max_depth == 2:
        weights = [0.36, 0.64]
    elif max_depth == 3:
        weights = [0.24, 0.32, 0.44]
    else:
        weights = [0.19, 0.24, 0.26, 0.31]

    avail_w = tree_area.w - conn_gap * (max_depth - 1)
    col_ws = [avail_w * w for w in weights]
    col_xs: list[float] = []
    cx = tree_area.x
    for cw in col_ws:
        col_xs.append(cx)
        cx += cw + conn_gap

    # Level headers across top
    if level_headers:
        for d in range(min(max_depth, len(level_headers))):
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_thdr_{d}",
                    kind="rect",
                    rect=Rect(col_xs[d], area.y, col_ws[d], hdr_h),
                    fill=tokens.surface_subtle,
                    stroke=tokens.card_border,
                    stroke_width=0.5,
                    paragraphs=[
                        Paragraph.simple(
                            level_headers[d].upper(),
                            font_family=tokens.body_font,
                            font_size=8.0,
                            bold=True,
                            color=tokens.text_primary,
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(4.0, 2.0, 4.0, 2.0),
                    role="container",
                    z_index=15,
                    allow_overlap=False,
                )
            )

    # Assign leaf vertical slots deterministically
    leaf_gap = 8.0
    slot_h = (tree_area.h - leaf_gap * max(0, total_leaves - 1)) / max(1, total_leaves)
    leaf_box_h = min(46.0, max(24.0, slot_h))
    node_counter = [0]

    def layout_node(node: dict[str, Any], depth: int, leaf_start: int) -> tuple[Rect, int]:
        children = node.get("children") or []
        d_clamped = min(depth, max_depth - 1)
        nx = col_xs[d_clamped]
        nw = col_ws[d_clamped]
        my_idx = node_counter[0]
        node_counter[0] += 1

        if not children or depth >= max_depth - 1:
            slot_top = tree_area.y + leaf_start * (slot_h + leaf_gap)
            ny = slot_top + (slot_h - leaf_box_h) / 2.0
            nrect = Rect(nx, ny, nw, leaf_box_h)
            _emit_tree_node(elems, f"{prefix_id}_n_{my_idx}", nrect, node, depth, is_leaf=True, tokens=tokens)
            return (nrect, leaf_start + 1)

        child_rects: list[Rect] = []
        cursor = leaf_start
        for ch in children:
            crect, cursor = layout_node(ch, depth + 1, cursor)
            child_rects.append(crect)

        mid_y = (child_rects[0].cy + child_rects[-1].cy) / 2.0
        nh = min(56.0 if depth == 0 else 44.0, max(30.0, (child_rects[-1].bottom - child_rects[0].y) * 0.55))
        ny = max(tree_area.y, min(tree_area.bottom - nh, mid_y - nh / 2.0))
        nrect = Rect(nx, ny, nw, nh)
        _emit_tree_node(elems, f"{prefix_id}_n_{my_idx}", nrect, node, depth, is_leaf=False, tokens=tokens)

        # Orthogonal elbow connectors: parent right -> bus_x -> vertical bus -> child lefts
        bus_x = nrect.right + conn_gap / 2.0
        elems.append(
            LineIR(
                id=f"{prefix_id}_c_out_{my_idx}",
                x1=nrect.right,
                y1=nrect.cy,
                x2=bus_x,
                y2=nrect.cy,
                color=tokens.rule_axis,
                width=tokens.connector_pt,
                role="connector",
                z_index=14,
            )
        )
        if len(child_rects) > 1:
            elems.append(
                LineIR(
                    id=f"{prefix_id}_c_bus_{my_idx}",
                    x1=bus_x,
                    y1=child_rects[0].cy,
                    x2=bus_x,
                    y2=child_rects[-1].cy,
                    color=tokens.rule_axis,
                    width=tokens.connector_pt,
                    role="connector",
                    z_index=14,
                )
            )
        for ci, crect in enumerate(child_rects):
            elems.append(
                LineIR(
                    id=f"{prefix_id}_c_in_{my_idx}_{ci}",
                    x1=bus_x,
                    y1=crect.cy,
                    x2=crect.x,
                    y2=crect.cy,
                    color=tokens.rule_axis,
                    width=tokens.connector_pt,
                    role="connector",
                    z_index=14,
                )
            )

        return (nrect, cursor)

    layout_node(root, 0, 0)
    return elems


def _emit_tree_node(
    elems: list[SlideElement],
    nid: str,
    rect: Rect,
    node: dict[str, Any],
    depth: int,
    *,
    is_leaf: bool,
    tokens: DesignTokens,
) -> None:
    label = str(node.get("label", ""))
    sublabel = str(node.get("sublabel", ""))
    metric = str(node.get("metric", ""))
    highlight = bool(node.get("highlight"))

    if depth == 0:
        fill = tokens.accent_navy
        stroke = tokens.accent_navy
        fg = tokens.text_inverse
        sub_fg = tokens.text_inverse_muted
    elif highlight:
        fill = tokens.surface_tint
        stroke = tokens.accent_blue
        fg = tokens.text_primary
        sub_fg = tokens.text_secondary
    elif depth == 1:
        fill = tokens.bg_light
        stroke = tokens.accent_navy
        fg = tokens.text_primary
        sub_fg = tokens.text_secondary
    else:
        fill = tokens.bg_light
        stroke = tokens.card_border
        fg = tokens.text_body
        sub_fg = tokens.text_muted

    metric_w = 0.0
    if metric and is_leaf:
        metric_w = min(rect.w * 0.34, max(44.0, estimate_text_width_pt(metric, 8.0, tokens.body_font, bold=True) + 12.0))

    elems.append(
        ShapeIR(
            id=nid,
            kind="rect",
            rect=rect,
            fill=fill,
            stroke=stroke,
            stroke_width=1.25 if (depth == 0 or highlight) else 0.75,
            role="container",
            z_index=18,
            allow_overlap=False,
        )
    )
    if depth == 1 or highlight:
        elems.append(
            ShapeIR(
                id=f"{nid}_bar",
                kind="rect",
                rect=Rect(rect.x, rect.y, 3.0, rect.h),
                fill=tokens.accent_blue if highlight else tokens.accent_navy,
                role="accent",
                z_index=20,
                allow_overlap=True,
            )
        )

    text_w = rect.w - metric_w - 10.0
    fsize = fit_font_size(
        label,
        text_w,
        rect.h - (10.0 if sublabel else 4.0),
        font_family=tokens.body_font,
        bold=(depth <= 1 or highlight),
        max_pt=10.0 if depth == 0 else 9.0,
        min_pt=7.5,
        max_lines=2,
    )
    paras = [
        Paragraph.simple(
            label,
            font_family=tokens.body_font,
            font_size=fsize,
            bold=(depth <= 1 or highlight),
            color=fg,
            align="center" if depth == 0 else "left",
            space_after=1.0 if sublabel else 0.0,
            line_spacing=1.1,
        )
    ]
    if sublabel:
        paras.append(
            Paragraph.simple(
                sublabel,
                font_family=tokens.body_font,
                font_size=7.5,
                color=sub_fg,
                align="center" if depth == 0 else "left",
                space_after=0.0,
            )
        )

    elems.append(
        ShapeIR(
            id=f"{nid}_txt",
            kind="textbox",
            rect=Rect(rect.x + 6.0, rect.y + 2.0, max(20.0, text_w), max(12.0, rect.h - 4.0)),
            paragraphs=paras,
            valign="middle",
            padding=(1.0, 0.0, 1.0, 0.0),
            role="text",
            z_index=22,
            allow_overlap=True,
        )
    )

    if metric and metric_w > 0:
        b_h = min(18.0, rect.h - 6.0)
        b_rect = Rect(rect.right - metric_w - 4.0, rect.cy - b_h / 2.0, metric_w, b_h)
        elems.append(
            ShapeIR(
                id=f"{nid}_met",
                kind="round_rect",
                rect=b_rect,
                fill=tokens.accent_blue if highlight else tokens.surface_tint,
                paragraphs=[
                    Paragraph.simple(
                        metric,
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=True,
                        color=tokens.text_inverse if highlight else tokens.accent_blue,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(2.0, 0.0, 2.0, 0.0),
                role="badge",
                z_index=24,
                allow_overlap=True,
            )
        )


# ---------------------------------------------------------------------------
# 3. 2x2 Strategic Matrix (arrowed axes + 4 styled quadrants + optional item pills)
# ---------------------------------------------------------------------------


def build_matrix_2x2(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    x_axis = content.get("x_axis", {})
    y_axis = content.get("y_axis", {})
    quadrants = content.get("quadrants", {})
    plotted_items: list[dict[str, Any]] = content.get("plotted_items", [])

    y_gutter = 58.0
    x_gutter = 42.0
    grid_rect = Rect(area.x + y_gutter, area.y + 4.0, area.w - y_gutter - 4.0, area.h - x_gutter - 4.0)
    q_gap = 8.0
    qw = (grid_rect.w - q_gap) / 2.0
    qh = (grid_rect.h - q_gap) / 2.0

    # Y-axis arrow (bottom to top)
    axis_x = grid_rect.x - 12.0
    axis_y = grid_rect.bottom + 12.0
    elems.append(
        LineIR(
            id=f"{prefix_id}_yaxis",
            x1=axis_x,
            y1=axis_y,
            x2=axis_x,
            y2=grid_rect.y,
            color=tokens.accent_navy,
            width=1.5,
            end_arrow=True,
            role="chart_axis",
            z_index=24,
        )
    )
    # X-axis arrow (left to right)
    elems.append(
        LineIR(
            id=f"{prefix_id}_xaxis",
            x1=axis_x,
            y1=axis_y,
            x2=grid_rect.right,
            y2=axis_y,
            color=tokens.accent_navy,
            width=1.5,
            end_arrow=True,
            role="chart_axis",
            z_index=24,
        )
    )

    # Axis labels and Low / High endpoints
    y_lbl = str(y_axis.get("label", "Strategic Value"))
    y_low = str(y_axis.get("low", "Low"))
    y_high = str(y_axis.get("high", "High"))
    x_lbl = str(x_axis.get("label", "Execution Readiness"))
    x_low = str(x_axis.get("low", "Low"))
    x_high = str(x_axis.get("high", "High"))

    elems.append(
        ShapeIR(
            id=f"{prefix_id}_yhigh",
            kind="textbox",
            rect=Rect(area.x, grid_rect.y, y_gutter - 16.0, 16.0),
            paragraphs=[Paragraph.simple(y_high, font_family=tokens.body_font, font_size=8.0, bold=True, color=tokens.text_secondary, align="right", space_after=0.0)],
            valign="top",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_ymid",
            kind="textbox",
            rect=Rect(area.x, grid_rect.cy - 28.0, y_gutter - 16.0, 56.0),
            paragraphs=[Paragraph.simple(y_lbl, font_family=tokens.body_font, font_size=8.5, bold=True, color=tokens.text_primary, align="right", space_after=0.0, line_spacing=1.1)],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_ylow",
            kind="textbox",
            rect=Rect(area.x, grid_rect.bottom - 16.0, y_gutter - 16.0, 16.0),
            paragraphs=[Paragraph.simple(y_low, font_family=tokens.body_font, font_size=8.0, color=tokens.text_muted, align="right", space_after=0.0)],
            valign="bottom",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )

    elems.append(
        ShapeIR(
            id=f"{prefix_id}_xlow",
            kind="textbox",
            rect=Rect(grid_rect.x, axis_y + 4.0, 90.0, 16.0),
            paragraphs=[Paragraph.simple(x_low, font_family=tokens.body_font, font_size=8.0, color=tokens.text_muted, align="left", space_after=0.0)],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_xmid",
            kind="textbox",
            rect=Rect(grid_rect.cx - 120.0, axis_y + 4.0, 240.0, 18.0),
            paragraphs=[Paragraph.simple(x_lbl, font_family=tokens.body_font, font_size=9.5, bold=True, color=tokens.text_primary, align="center", space_after=0.0)],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_xhigh",
            kind="textbox",
            rect=Rect(grid_rect.right - 90.0, axis_y + 4.0, 90.0, 16.0),
            paragraphs=[Paragraph.simple(x_high, font_family=tokens.body_font, font_size=8.0, bold=True, color=tokens.text_secondary, align="right", space_after=0.0)],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=24,
            allow_overlap=True,
        )
    )

    # 4 Quadrant containers
    q_layout = [
        ("top_left", Rect(grid_rect.x, grid_rect.y, qw, qh), False),
        ("top_right", Rect(grid_rect.x + qw + q_gap, grid_rect.y, qw, qh), True),
        ("bottom_left", Rect(grid_rect.x, grid_rect.y + qh + q_gap, qw, qh), False),
        ("bottom_right", Rect(grid_rect.x + qw + q_gap, grid_rect.y + qh + q_gap, qw, qh), False),
    ]
    for qkey, qrect, default_hl in q_layout:
        qd = quadrants.get(qkey, {})
        is_hl = bool(qd.get("highlight", default_hl))
        fill = tokens.surface_tint if is_hl else (tokens.surface_subtle if qkey == "bottom_left" else tokens.bg_light)
        border = tokens.accent_blue if is_hl else tokens.card_border

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_q_{qkey}",
                kind="rect",
                rect=qrect,
                fill=fill,
                stroke=border,
                stroke_width=1.25 if is_hl else 0.75,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_qbar_{qkey}",
                kind="rect",
                rect=Rect(qrect.x, qrect.y, qrect.w, 3.0),
                fill=tokens.accent_blue if is_hl else (tokens.accent_navy if qkey in ("top_left", "bottom_right") else tokens.chart_muted_2),
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )

        qtitle = str(qd.get("title", qkey.replace("_", " ").title()))
        qsub = str(qd.get("subtitle", ""))
        qitems = [str(x) for x in qd.get("items", [])]
        paras = [
            Paragraph.simple(
                qtitle,
                font_family=tokens.body_font,
                font_size=11.0,
                bold=True,
                color=tokens.accent_blue if is_hl else tokens.text_primary,
                space_after=2.0,
            )
        ]
        if qsub:
            paras.append(
                Paragraph.simple(
                    qsub,
                    font_family=tokens.body_font,
                    font_size=8.5,
                    italic=True,
                    color=tokens.text_secondary,
                    space_after=5.0,
                )
            )
        for it in qitems:
            paras.append(
                Paragraph.simple(
                    f"•  {it}",
                    font_family=tokens.body_font,
                    font_size=9.0,
                    color=tokens.text_body,
                    space_after=3.5,
                    line_spacing=1.15,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_qtxt_{qkey}",
                kind="textbox",
                rect=qrect.inset(10.0, 9.0, 10.0, 8.0),
                paragraphs=paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )

    # Optional positioned item pills (0..100 on X and Y)
    for idx, item in enumerate(plotted_items):
        lbl = str(item.get("label", ""))
        xv = max(4.0, min(96.0, float(item.get("x", 50.0))))
        yv = max(6.0, min(94.0, float(item.get("y", 50.0))))
        is_hl = bool(item.get("highlight"))
        pw = min(130.0, max(54.0, estimate_text_width_pt(lbl, 8.0, tokens.body_font, bold=True) + 16.0))
        ph = 20.0
        px = grid_rect.x + (xv / 100.0) * grid_rect.w - pw / 2.0
        py = grid_rect.bottom - (yv / 100.0) * grid_rect.h - ph / 2.0
        px = max(grid_rect.x + 6.0, min(grid_rect.right - pw - 6.0, px))
        py = max(grid_rect.y + 32.0, min(grid_rect.bottom - ph - 6.0, py))
        pfill = tokens.resolve_color(item.get("color"), tokens.accent_blue if is_hl else tokens.accent_navy)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_pill_{idx}",
                kind="round_rect",
                rect=Rect(px, py, pw, ph),
                fill=pfill,
                paragraphs=[
                    Paragraph.simple(
                        lbl,
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=True,
                        color=contrast_text_color(pfill),
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(4.0, 1.0, 4.0, 1.0),
                role="badge",
                z_index=28,
                allow_overlap=True,
            )
        )

    return elems


# ---------------------------------------------------------------------------
# 4. Layered Architecture / Operating-Model Stack (horizontal bands + vertical rails)
# ---------------------------------------------------------------------------


def build_layered_stack(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    layers: list[dict[str, Any]] = content.get("layers", [])
    left_rail = content.get("left_rail")
    right_rail = content.get("right_rail")
    if not layers:
        return elems

    rail_w = 104.0
    rail_gap = 10.0
    stack_x = area.x + (rail_w + rail_gap if left_rail else 0.0)
    stack_w = area.w - (rail_w + rail_gap if left_rail else 0.0) - (rail_w + rail_gap if right_rail else 0.0)

    def emit_rail(rid: str, rrect: Rect, rail_spec: dict[str, Any], accent: str) -> None:
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_{rid}_bg",
                kind="rect",
                rect=rrect,
                fill=tokens.accent_navy if accent == "navy" else tokens.surface_subtle,
                stroke=tokens.accent_navy if accent == "navy" else tokens.card_border,
                stroke_width=0.75,
                role="container",
                z_index=14,
                allow_overlap=False,
            )
        )
        is_dark = accent == "navy"
        if not is_dark:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_{rid}_bar",
                    kind="rect",
                    rect=Rect(rrect.x, rrect.y, rrect.w, 3.0),
                    fill=tokens.accent_blue,
                    role="accent",
                    z_index=16,
                    allow_overlap=True,
                )
            )
        rtitle = str(rail_spec.get("title", "Governance"))
        ritems = [str(x) for x in rail_spec.get("items", [])]
        paras = [
            Paragraph.simple(
                rtitle,
                font_family=tokens.body_font,
                font_size=9.5,
                bold=True,
                color=tokens.text_inverse if is_dark else tokens.text_primary,
                align="left",
                space_after=8.0,
            )
        ]
        for it in ritems:
            paras.append(
                Paragraph.simple(
                    f"•  {it}",
                    font_family=tokens.body_font,
                    font_size=8.0,
                    color=tokens.text_inverse_muted if is_dark else tokens.text_body,
                    align="left",
                    space_after=5.0,
                    line_spacing=1.15,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_{rid}_txt",
                kind="textbox",
                rect=rrect.inset(8.0, 10.0, 8.0, 8.0),
                paragraphs=paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )

    if isinstance(left_rail, dict):
        emit_rail("lrail", Rect(area.x, area.y, rail_w, area.h), left_rail, "navy")
    if isinstance(right_rail, dict):
        emit_rail("rrail", Rect(area.right - rail_w, area.y, rail_w, area.h), right_rail, "light")

    n_layers = len(layers)
    row_gap = 8.0
    layer_h = (area.h - row_gap * (n_layers - 1)) / n_layers
    label_w = min(145.0, stack_w * 0.22)
    seq = tokens.chart_sequential

    for li, layer in enumerate(layers):
        ly = area.y + li * (layer_h + row_gap)
        is_hl = bool(layer.get("highlight"))
        lcolor = tokens.resolve_color(layer.get("color"), tokens.accent_blue if is_hl else seq[min(li, len(seq) - 1)])

        # Outer band container
        band_rect = Rect(stack_x, ly, stack_w, layer_h)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_layer_{li}",
                kind="rect",
                rect=band_rect,
                fill=tokens.surface_tint if is_hl else tokens.surface_subtle,
                stroke=tokens.accent_blue if is_hl else tokens.card_border,
                stroke_width=1.0 if is_hl else 0.75,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )

        # Left layer header block
        lfg = contrast_text_color(lcolor)
        lparas = [
            Paragraph.simple(
                str(layer.get("name", f"Layer {li + 1}")),
                font_family=tokens.body_font,
                font_size=9.5,
                bold=True,
                color=lfg,
                align="left",
                space_after=2.0,
            )
        ]
        if layer.get("subtitle"):
            lparas.append(
                Paragraph.simple(
                    str(layer["subtitle"]),
                    font_family=tokens.body_font,
                    font_size=7.5,
                    color=tokens.text_inverse_muted if lfg == "#FFFFFF" else tokens.text_secondary,
                    align="left",
                    space_after=0.0,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_lhdr_{li}",
                kind="rect",
                rect=Rect(stack_x, ly, label_w, layer_h),
                fill=lcolor,
                paragraphs=lparas,
                valign="middle",
                padding=(8.0, 4.0, 6.0, 4.0),
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )

        # Nested capability boxes inside the band
        modules: list[dict[str, Any]] = layer.get("modules", [])
        if modules:
            mod_area = Rect(stack_x + label_w + 8.0, ly + 7.0, stack_w - label_w - 16.0, max(24.0, layer_h - 14.0))
            mgap = 7.0
            mw = (mod_area.w - mgap * (len(modules) - 1)) / len(modules)
            for mi, mod in enumerate(modules):
                mx = mod_area.x + mi * (mw + mgap)
                m_hl = bool(mod.get("highlight"))
                mtitle = str(mod.get("title", ""))
                mdetail = str(mod.get("detail", ""))
                mparas = [
                    Paragraph.simple(
                        mtitle,
                        font_family=tokens.body_font,
                        font_size=8.5 if len(modules) <= 4 else 7.8,
                        bold=True,
                        color=tokens.accent_blue if m_hl else tokens.text_primary,
                        align="center",
                        space_after=1.5 if mdetail else 0.0,
                        line_spacing=1.1,
                    )
                ]
                if mdetail:
                    mparas.append(
                        Paragraph.simple(
                            mdetail,
                            font_family=tokens.body_font,
                            font_size=7.5,
                            color=tokens.text_secondary,
                            align="center",
                            space_after=0.0,
                            line_spacing=1.1,
                        )
                    )
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_mod_{li}_{mi}",
                        kind="rect",
                        rect=Rect(mx, mod_area.y, mw, mod_area.h),
                        fill=tokens.bg_light,
                        stroke=tokens.accent_blue if m_hl else tokens.card_border,
                        stroke_width=1.1 if m_hl else 0.75,
                        paragraphs=mparas,
                        valign="middle",
                        padding=(4.0, 3.0, 4.0, 3.0),
                        role="badge",
                        z_index=20,
                        allow_overlap=True,
                    )
                )

    return elems


# ---------------------------------------------------------------------------
# 5. Transformation Shift ("From -> To" rows with directional chevron arrows)
# ---------------------------------------------------------------------------


def build_transformation_shift(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    rows: list[dict[str, Any]] = content.get("rows", [])
    if not rows:
        return elems

    has_dim = any(bool(r.get("dimension")) for r in rows)
    dim_w = 122.0 if has_dim else 0.0
    dim_gap = 10.0 if has_dim else 0.0
    arrow_w = 34.0
    arrow_gap = 10.0
    card_w = (area.w - dim_w - dim_gap - arrow_w - 2.0 * arrow_gap) / 2.0

    from_x = area.x + dim_w + dim_gap
    arrow_x = from_x + card_w + arrow_gap
    to_x = arrow_x + arrow_w + arrow_gap

    # Column headers
    hdr_h = 26.0
    if has_dim:
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_hdr_dim",
                kind="rect",
                rect=Rect(area.x, area.y, dim_w, hdr_h),
                fill=tokens.surface_subtle,
                paragraphs=[
                    Paragraph.simple(
                        str(content.get("dimension_header", "DIMENSION")).upper(),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.text_secondary,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(8.0, 2.0, 4.0, 2.0),
                role="container",
                z_index=15,
                allow_overlap=False,
            )
        )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_hdr_from",
            kind="rect",
            rect=Rect(from_x, area.y, card_w, hdr_h),
            fill=tokens.surface_muted,
            paragraphs=[
                Paragraph.simple(
                    str(content.get("from_header", "FROM: Current State")).upper(),
                    font_family=tokens.body_font,
                    font_size=9.0,
                    bold=True,
                    color=tokens.text_secondary,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(10.0, 2.0, 6.0, 2.0),
            role="container",
            z_index=15,
            allow_overlap=False,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_hdr_to",
            kind="rect",
            rect=Rect(to_x, area.y, card_w, hdr_h),
            fill=tokens.accent_navy,
            paragraphs=[
                Paragraph.simple(
                    str(content.get("to_header", "TO: Target Operating State")).upper(),
                    font_family=tokens.body_font,
                    font_size=9.0,
                    bold=True,
                    color=tokens.text_inverse,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(10.0, 2.0, 6.0, 2.0),
            role="container",
            z_index=15,
            allow_overlap=False,
        )
    )

    body_top = area.y + hdr_h + 10.0
    row_gap = 9.0
    row_h = (area.bottom - body_top - row_gap * (len(rows) - 1)) / len(rows)

    for idx, row in enumerate(rows):
        ry = body_top + idx * (row_h + row_gap)

        if has_dim:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_dim_{idx}",
                    kind="rect",
                    rect=Rect(area.x, ry, dim_w, row_h),
                    fill=tokens.bg_light,
                    stroke=tokens.card_border,
                    stroke_width=0.75,
                    paragraphs=[
                        Paragraph.simple(
                            str(row.get("dimension", "")),
                            font_family=tokens.body_font,
                            font_size=9.5,
                            bold=True,
                            color=tokens.text_primary,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(8.0, 4.0, 6.0, 4.0),
                    role="container",
                    z_index=15,
                    allow_overlap=False,
                )
            )

        # From card (muted cool gray)
        fparas = [
            Paragraph.simple(
                str(row.get("from_title", "")),
                font_family=tokens.body_font,
                font_size=9.5,
                bold=True,
                color=tokens.text_secondary,
                space_after=2.0,
            )
        ]
        if row.get("from_detail"):
            fparas.append(
                Paragraph.simple(
                    str(row["from_detail"]),
                    font_family=tokens.body_font,
                    font_size=8.5,
                    color=tokens.text_muted,
                    space_after=0.0,
                    line_spacing=1.15,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_from_{idx}",
                kind="rect",
                rect=Rect(from_x, ry, card_w, row_h),
                fill=tokens.surface_subtle,
                stroke=tokens.card_border,
                stroke_width=0.75,
                paragraphs=fparas,
                valign="middle",
                padding=(10.0, 5.0, 10.0, 5.0),
                role="container",
                z_index=15,
                allow_overlap=False,
            )
        )

        # Center directional chevron arrow
        ah = min(26.0, row_h * 0.45)
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_arr_{idx}",
                kind="chevron",
                rect=Rect(arrow_x, ry + (row_h - ah) / 2.0, arrow_w, ah),
                fill=tokens.accent_blue,
                role="accent",
                z_index=18,
                allow_overlap=False,
            )
        )

        # To card (focal white/tint card with electric-blue left accent bar)
        impact = str(row.get("impact", ""))
        imp_w = 0.0
        if impact:
            imp_w = min(92.0, max(52.0, estimate_text_width_pt(impact, 8.0, tokens.body_font, bold=True) + 14.0))

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_to_{idx}",
                kind="rect",
                rect=Rect(to_x, ry, card_w, row_h),
                fill=tokens.surface_tint,
                stroke=tokens.accent_blue,
                stroke_width=0.9,
                role="container",
                z_index=15,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_tobar_{idx}",
                kind="rect",
                rect=Rect(to_x, ry, 3.5, row_h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=18,
                allow_overlap=True,
            )
        )
        tparas = [
            Paragraph.simple(
                str(row.get("to_title", "")),
                font_family=tokens.body_font,
                font_size=9.5,
                bold=True,
                color=tokens.text_primary,
                space_after=2.0,
            )
        ]
        if row.get("to_detail"):
            tparas.append(
                Paragraph.simple(
                    str(row["to_detail"]),
                    font_family=tokens.body_font,
                    font_size=8.5,
                    color=tokens.text_body,
                    space_after=0.0,
                    line_spacing=1.15,
                )
            )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_totxt_{idx}",
                kind="textbox",
                rect=Rect(to_x + 11.0, ry + 4.0, card_w - imp_w - 18.0, row_h - 8.0),
                paragraphs=tparas,
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )
        if impact and imp_w > 0:
            ih = min(20.0, row_h - 10.0)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_imp_{idx}",
                    kind="round_rect",
                    rect=Rect(to_x + card_w - imp_w - 6.0, ry + (row_h - ih) / 2.0, imp_w, ih),
                    fill=tokens.accent_blue,
                    paragraphs=[
                        Paragraph.simple(
                            impact,
                            font_family=tokens.body_font,
                            font_size=7.8,
                            bold=True,
                            color=tokens.text_inverse,
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(3.0, 1.0, 3.0, 1.0),
                    role="badge",
                    z_index=22,
                    allow_overlap=True,
                )
            )

    return elems


# ---------------------------------------------------------------------------
# 6. Gantt Implementation Roadmap (workstreams, bars, milestones, owner/status)
# ---------------------------------------------------------------------------


def build_gantt_roadmap(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    periods: list[str] = [str(p) for p in content.get("periods", [])]
    workstreams: list[dict[str, Any]] = content.get("workstreams", [])
    if not periods or not workstreams:
        return elems

    show_owner = bool(content.get("show_owner_column", any(w.get("owner") or w.get("status") for w in workstreams)))
    ws_col_w = min(195.0, area.w * 0.24)
    owner_col_w = 104.0 if show_owner else 0.0
    timeline_x = area.x + ws_col_w
    timeline_w = area.w - ws_col_w - owner_col_w
    owner_x = timeline_x + timeline_w

    legend_items: list[dict[str, Any]] = content.get("legend", [])
    legend_h = 22.0 if legend_items else 0.0
    hdr_h = 26.0
    body_top = area.y + hdr_h
    body_h = area.h - hdr_h - legend_h - (6.0 if legend_h else 0.0)
    n_ws = len(workstreams)
    n_per = len(periods)
    row_h = body_h / n_ws
    per_w = timeline_w / n_per

    # Header bar
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_ghdr_ws",
            kind="rect",
            rect=Rect(area.x, area.y, ws_col_w, hdr_h),
            fill=tokens.accent_navy,
            paragraphs=[
                Paragraph.simple(
                    "WORKSTREAM",
                    font_family=tokens.body_font,
                    font_size=8.5,
                    bold=True,
                    color=tokens.text_inverse,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(8.0, 2.0, 4.0, 2.0),
            role="container",
            z_index=18,
            allow_overlap=False,
        )
    )
    for pi, per in enumerate(periods):
        px = timeline_x + pi * per_w
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ghdr_p_{pi}",
                kind="rect",
                rect=Rect(px, area.y, per_w, hdr_h),
                fill=tokens.accent_navy if pi % 2 == 0 else tokens.accent_royal,
                paragraphs=[
                    Paragraph.simple(
                        per,
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.text_inverse,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(2.0, 2.0, 2.0, 2.0),
                role="container",
                z_index=18,
                allow_overlap=False,
            )
        )
    if show_owner:
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ghdr_own",
                kind="rect",
                rect=Rect(owner_x, area.y, owner_col_w, hdr_h),
                fill=tokens.accent_navy,
                paragraphs=[
                    Paragraph.simple(
                        str(content.get("owner_header", "OWNER / STATUS")).upper(),
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=True,
                        color=tokens.text_inverse,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(4.0, 2.0, 4.0, 2.0),
                role="container",
                z_index=18,
                allow_overlap=False,
            )
        )

    # Alternating row backgrounds + horizontal dividers
    for wi in range(n_ws):
        ry = body_top + wi * row_h
        if wi % 2 == 1:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_grow_bg_{wi}",
                    kind="rect",
                    rect=Rect(area.x, ry, area.w, row_h),
                    fill=tokens.table_row_alt,
                    role="background",
                    z_index=10,
                    allow_overlap=True,
                )
            )
        elems.append(
            LineIR(
                id=f"{prefix_id}_grow_ln_{wi}",
                x1=area.x,
                y1=ry + row_h,
                x2=area.right,
                y2=ry + row_h,
                color=tokens.rule_subtle,
                width=0.5,
                role="chart_grid",
                z_index=14,
            )
        )

    # Vertical period gridlines
    for pi in range(n_per + 1):
        gx = timeline_x + pi * per_w
        elems.append(
            LineIR(
                id=f"{prefix_id}_ggrid_{pi}",
                x1=gx,
                y1=body_top,
                x2=gx,
                y2=body_top + body_h,
                color=tokens.rule_gridline,
                width=0.6,
                role="chart_grid",
                z_index=14,
            )
        )

    # Optional vertical "Today" marker
    today_at = content.get("today_at")
    if today_at is not None:
        tx = timeline_x + max(0.0, min(float(n_per), float(today_at))) * per_w
        elems.append(
            LineIR(
                id=f"{prefix_id}_gtoday",
                x1=tx,
                y1=body_top,
                x2=tx,
                y2=body_top + body_h,
                color=tokens.negative,
                width=1.25,
                dash="dash",
                role="annotation",
                z_index=28,
            )
        )

    seq = tokens.chart_sequential
    for wi, ws in enumerate(workstreams):
        ry = body_top + wi * row_h
        # Workstream name
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_gws_{wi}",
                kind="textbox",
                rect=Rect(area.x + 6.0, ry + 2.0, ws_col_w - 10.0, row_h - 4.0),
                paragraphs=[
                    Paragraph.simple(
                        str(ws.get("name", f"Workstream {wi + 1}")),
                        font_family=tokens.body_font,
                        font_size=8.8,
                        bold=True,
                        color=tokens.text_primary,
                        align="left",
                        space_after=0.0,
                        line_spacing=1.1,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )

        # Phase bars
        bars = ws.get("bars", [])
        has_ms = bool(ws.get("milestones"))
        bar_h = min(21.0, max(14.0, row_h * 0.38))
        bar_y = ry + (8.0 if has_ms else (row_h - bar_h) / 2.0)
        for bi, bar in enumerate(bars):
            st = max(0.0, min(float(n_per), float(bar.get("start", 0.0))))
            en = max(st + 0.15, min(float(n_per), float(bar.get("end", st + 1.0))))
            bx = timeline_x + st * per_w + 2.0
            bw = max(14.0, (en - st) * per_w - 4.0)
            is_hl = bool(bar.get("highlight"))
            bfill = tokens.resolve_color(bar.get("color"), tokens.accent_blue if is_hl else seq[min(wi, len(seq) - 1)])
            blbl = str(bar.get("label", ""))
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_gbar_{wi}_{bi}",
                    kind="round_rect",
                    rect=Rect(bx, bar_y, bw, bar_h),
                    fill=bfill,
                    paragraphs=[
                        Paragraph.simple(
                            blbl,
                            font_family=tokens.body_font,
                            font_size=7.8 if bw >= 65.0 else 7.0,
                            bold=True,
                            color=contrast_text_color(bfill),
                            align="center",
                            space_after=0.0,
                        )
                    ]
                    if blbl and bw >= 34.0
                    else [],
                    valign="middle",
                    padding=(3.0, 0.0, 3.0, 0.0),
                    role="chart_bar",
                    z_index=22,
                    allow_overlap=True,
                )
            )

        # Milestone diamonds placed cleanly below bar lane so bar text is never obstructed
        for mi, ms in enumerate(ws.get("milestones", [])):
            at = max(0.05, min(float(n_per) - 0.05, float(ms.get("at", 0.5))))
            mx = timeline_x + at * per_w
            d_sz = 10.0
            my = min(ry + row_h - d_sz / 2.0 - 4.0, bar_y + bar_h + 9.0)
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_gms_{wi}_{mi}",
                    kind="diamond",
                    rect=Rect(mx - d_sz / 2.0, my - d_sz / 2.0, d_sz, d_sz),
                    fill=tokens.accent_navy,
                    stroke=tokens.bg_light,
                    stroke_width=0.9,
                    role="badge",
                    z_index=26,
                    allow_overlap=True,
                )
            )
            mlbl = str(ms.get("label", ""))
            if mlbl:
                mlw = min(96.0, max(36.0, estimate_text_width_pt(mlbl, 7.2, tokens.body_font, bold=True) + 8.0))
                # Place label to the right of diamond unless near right edge
                if mx + d_sz / 2.0 + 3.0 + mlw <= timeline_x + timeline_w - 2.0:
                    mlx = mx + d_sz / 2.0 + 3.0
                    malign = "left"
                else:
                    mlx = max(timeline_x + 2.0, mx - d_sz / 2.0 - 3.0 - mlw)
                    malign = "right"
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_gmsl_{wi}_{mi}",
                        kind="textbox",
                        rect=Rect(mlx, my - 6.5, mlw, 13.0),
                        paragraphs=[
                            Paragraph.simple(
                                mlbl,
                                font_family=tokens.body_font,
                                font_size=7.2,
                                bold=True,
                                color=tokens.text_primary,
                                align=malign,
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="chart_label",
                        z_index=27,
                        allow_overlap=True,
                    )
                )

        # Owner / Status column
        if show_owner:
            owner = str(ws.get("owner", ""))
            status = str(ws.get("status", ""))
            if owner:
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_gown_{wi}",
                        kind="textbox",
                        rect=Rect(owner_x + 4.0, ry + 3.0, owner_col_w - 8.0, (row_h - 6.0) * (0.5 if status else 1.0)),
                        paragraphs=[
                            Paragraph.simple(
                                owner,
                                font_family=tokens.body_font,
                                font_size=8.0,
                                bold=True,
                                color=tokens.text_body,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="text",
                        z_index=20,
                        allow_overlap=True,
                    )
                )
            if status:
                st_low = status.lower()
                if any(k in st_low for k in ("track", "done", "complete", "green", "ready")):
                    pbg, pfg = tokens.positive_bg, tokens.positive
                elif any(k in st_low for k in ("risk", "delay", "red", "block")):
                    pbg, pfg = tokens.negative_bg, tokens.negative
                elif any(k in st_low for k in ("watch", "warn", "amber", "progress")):
                    pbg, pfg = tokens.warning_bg, tokens.warning
                else:
                    pbg, pfg = tokens.surface_tint, tokens.accent_blue
                ph = 15.0
                py = ry + row_h - ph - 4.0 if owner else ry + (row_h - ph) / 2.0
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_gstat_{wi}",
                        kind="round_rect",
                        rect=Rect(owner_x + 10.0, py, owner_col_w - 20.0, ph),
                        fill=pbg,
                        paragraphs=[
                            Paragraph.simple(
                                status,
                                font_family=tokens.body_font,
                                font_size=7.2,
                                bold=True,
                                color=pfg,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(2.0, 0.0, 2.0, 0.0),
                        role="badge",
                        z_index=22,
                        allow_overlap=True,
                    )
                )

    # Optional bottom legend strip
    if legend_items:
        leg_y = area.bottom - legend_h + 2.0
        cur_x = area.x
        for li, item in enumerate(legend_items):
            lbl = str(item.get("label", ""))
            col = tokens.resolve_color(item.get("color"), tokens.accent_blue)
            is_ms = "milestone" in lbl.lower()
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_gleg_sw_{li}",
                    kind="diamond" if is_ms else "rect",
                    rect=Rect(cur_x, leg_y + 4.0, 9.0, 9.0),
                    fill=col,
                    role="legend",
                    z_index=24,
                    allow_overlap=True,
                )
            )
            lw = estimate_text_width_pt(lbl, 8.0, tokens.body_font) + 8.0
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_gleg_tx_{li}",
                    kind="textbox",
                    rect=Rect(cur_x + 13.0, leg_y, lw, 17.0),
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
            cur_x += 13.0 + lw + 16.0

    return elems


# ---------------------------------------------------------------------------
# 7. Porter's Five Forces (cruciform 5-box inward-arrow topology)
# ---------------------------------------------------------------------------


def _rating_colors(rating: str, tokens: DesignTokens) -> tuple[str, str]:
    r = rating.strip().upper()
    if r in ("HIGH", "SEVERE", "CRITICAL"):
        return (tokens.negative_bg, tokens.negative)
    if r in ("LOW", "FAVORABLE", "WEAK"):
        return (tokens.positive_bg, tokens.positive)
    return (tokens.warning_bg, tokens.warning)


def _render_force_card(
    elems: list[SlideElement],
    cid: str,
    rect: Rect,
    data: dict[str, Any],
    default_title: str,
    tokens: DesignTokens,
    *,
    is_center: bool = False,
) -> None:
    title = str(data.get("title") or default_title)
    rating = str(data.get("rating") or "").strip().upper()
    bullets = [str(b) for b in (data.get("bullets") or data.get("items") or [])][:4]

    fill = tokens.surface_tint if is_center else tokens.surface_subtle
    border = tokens.accent_blue if is_center else tokens.card_border
    border_w = 1.25 if is_center else tokens.card_border_pt
    top_bar_col = tokens.accent_blue if is_center else tokens.bg_dark

    elems.append(
        ShapeIR(
            id=f"{cid}_bg",
            kind="rect",
            rect=rect,
            fill=fill,
            stroke=border,
            stroke_width=border_w,
            role="container",
            z_index=12,
            allow_overlap=False,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{cid}_bar",
            kind="rect",
            rect=Rect(rect.x, rect.y, rect.w, 3.0),
            fill=top_bar_col,
            role="accent",
            z_index=15,
            allow_overlap=True,
        )
    )

    badge_w = 50.0 if rating else 0.0
    title_w = rect.w - 14.0 - (badge_w + 6.0 if rating else 0.0)
    tsize = fit_font_size(
        title,
        title_w,
        24.0,
        font_family=tokens.body_font,
        bold=True,
        max_pt=10.5,
        min_pt=8.2,
        max_lines=2,
        pad_x=2.0,
        pad_y=1.0,
    )
    elems.append(
        ShapeIR(
            id=f"{cid}_title",
            kind="textbox",
            rect=Rect(rect.x + 7.0, rect.y + 5.0, max(30.0, title_w), 24.0),
            paragraphs=[
                Paragraph.simple(
                    title,
                    font_family=tokens.body_font,
                    font_size=tsize,
                    bold=True,
                    color=tokens.text_primary,
                    space_after=0.0,
                )
            ],
            valign="top",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=16,
            allow_overlap=True,
        )
    )

    if rating:
        pbg, pfg = _rating_colors(rating, tokens)
        elems.append(
            ShapeIR(
                id=f"{cid}_rate",
                kind="round_rect",
                rect=Rect(rect.right - badge_w - 6.0, rect.y + 6.0, badge_w, 15.0),
                fill=pbg,
                stroke=pfg,
                stroke_width=0.6,
                paragraphs=[
                    Paragraph.simple(
                        rating,
                        font_family=tokens.body_font,
                        font_size=7.0,
                        bold=True,
                        color=pfg,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(1.0, 0.0, 1.0, 0.0),
                role="badge",
                z_index=17,
                allow_overlap=True,
            )
        )

    if bullets:
        bsize = 8.3 if rect.h >= 100.0 else 7.8
        bparas = [
            Paragraph.simple(
                f"•  {b}",
                font_family=tokens.body_font,
                font_size=bsize,
                color=tokens.text_body,
                space_after=2.0,
                line_spacing=1.12,
            )
            for b in bullets
        ]
        elems.append(
            ShapeIR(
                id=f"{cid}_body",
                kind="textbox",
                rect=Rect(rect.x + 7.0, rect.y + 30.0, rect.w - 14.0, max(18.0, rect.h - 34.0)),
                paragraphs=bparas,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=16,
                allow_overlap=True,
            )
        )


def build_porters_five_forces(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    synthesis = str(content.get("synthesis") or content.get("overall_attractiveness") or "").strip()
    synth_h = 34.0 if synthesis else 0.0
    work_h = area.h - (synth_h + 8.0 if synthesis else 0.0)

    col_gap = 26.0
    row_gap = 20.0
    box_w = (area.w - 2.0 * col_gap) / 3.0
    box_h = (work_h - 2.0 * row_gap) / 3.0

    top_r = Rect(area.x + box_w + col_gap, area.y, box_w, box_h)
    mid_y = area.y + box_h + row_gap
    left_r = Rect(area.x, mid_y, box_w, box_h)
    center_r = Rect(area.x + box_w + col_gap, mid_y, box_w, box_h)
    right_r = Rect(area.x + 2.0 * (box_w + col_gap), mid_y, box_w, box_h)
    bot_r = Rect(area.x + box_w + col_gap, area.y + 2.0 * (box_h + row_gap), box_w, box_h)

    _render_force_card(elems, f"{prefix_id}_top", top_r, content.get("new_entrants") or {}, "Threat of New Entrants", tokens)
    _render_force_card(elems, f"{prefix_id}_left", left_r, content.get("suppliers") or {}, "Bargaining Power of Suppliers", tokens)
    _render_force_card(elems, f"{prefix_id}_center", center_r, content.get("rivalry") or {}, "Competitive Rivalry", tokens, is_center=True)
    _render_force_card(elems, f"{prefix_id}_right", right_r, content.get("buyers") or {}, "Bargaining Power of Buyers", tokens)
    _render_force_card(elems, f"{prefix_id}_bot", bot_r, content.get("substitutes") or {}, "Threat of Substitutes", tokens)

    # Four inward arrows pointing to center rivalry box
    arrows = [
        ("arr_top", top_r.cx, top_r.bottom + 2.0, center_r.cx, center_r.y - 2.0),
        ("arr_bot", bot_r.cx, bot_r.y - 2.0, center_r.cx, center_r.bottom + 2.0),
        ("arr_left", left_r.right + 2.0, left_r.cy, center_r.x - 2.0, center_r.cy),
        ("arr_right", right_r.x - 2.0, right_r.cy, center_r.right + 2.0, center_r.cy),
    ]
    for aid, x1, y1, x2, y2 in arrows:
        elems.append(
            LineIR(
                id=f"{prefix_id}_{aid}",
                x1=x1,
                y1=y1,
                x2=x2,
                y2=y2,
                color=tokens.accent_blue,
                width=1.75,
                end_arrow=True,
                role="connector",
                z_index=20,
            )
        )

    if synthesis:
        sy = area.y + work_h + 8.0
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_synth",
                kind="rect",
                rect=Rect(area.x, sy, area.w, synth_h),
                fill=tokens.bg_dark,
                paragraphs=[
                    Paragraph.simple(
                        synthesis,
                        font_family=tokens.body_font,
                        font_size=9.5,
                        bold=True,
                        color=tokens.text_inverse,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(12.0, 4.0, 12.0, 4.0),
                role="container",
                z_index=14,
                allow_overlap=False,
            )
        )

    return elems


# ---------------------------------------------------------------------------
# 8. 3x3 Matrix (GE-McKinsey 9-Box Portfolio OR Risk Heatmap + Sidebar)
# ---------------------------------------------------------------------------


def build_matrix_3x3(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    mode = str(content.get("mode", "risk_heatmap")).strip().lower()
    sidebar = content.get("sidebar") if isinstance(content.get("sidebar"), dict) else None

    if sidebar:
        grid_area = Rect(area.x, area.y, area.w * 0.64, area.h)
        sb_area = Rect(grid_area.right + 14.0, area.y, area.right - (grid_area.right + 14.0), area.h)
    else:
        grid_area = area
        sb_area = None

    y_axis = content.get("y_axis") or {}
    x_axis = content.get("x_axis") or {}
    y_label = str(y_axis.get("label") or ("Market Attractiveness" if mode == "ge_mckinsey" else "Likelihood / Probability"))
    x_label = str(x_axis.get("label") or ("Competitive Strength" if mode == "ge_mckinsey" else "Business Impact"))
    y_ticks = [str(t) for t in (y_axis.get("ticks") or ["Low", "Medium", "High"])][:3]
    x_ticks = [str(t) for t in (x_axis.get("ticks") or ["Low", "Medium", "High"])][:3]

    y_pad = 58.0
    x_pad = 44.0
    gx = grid_area.x + y_pad
    gy = grid_area.y + 4.0
    gw = grid_area.w - y_pad - 6.0
    gh = grid_area.h - x_pad - 6.0

    # Y and X arrow axes
    elems.append(LineIR(id=f"{prefix_id}_yaxis", x1=gx - 8.0, y1=gy + gh, x2=gx - 8.0, y2=gy, color=tokens.bg_dark, width=1.25, end_arrow=True, role="connector", z_index=20))
    elems.append(LineIR(id=f"{prefix_id}_xaxis", x1=gx, y1=gy + gh + 8.0, x2=gx + gw, y2=gy + gh + 8.0, color=tokens.bg_dark, width=1.25, end_arrow=True, role="connector", z_index=20))

    elems.append(
        ShapeIR(
            id=f"{prefix_id}_ylabel",
            kind="textbox",
            rect=Rect(grid_area.x, gy + gh * 0.30, y_pad - 14.0, 56.0),
            paragraphs=[Paragraph.simple(y_label, font_family=tokens.body_font, font_size=8.5, bold=True, color=tokens.text_primary, align="right")],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=18,
            allow_overlap=True,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_xlabel",
            kind="textbox",
            rect=Rect(gx, gy + gh + 24.0, gw, 18.0),
            paragraphs=[Paragraph.simple(x_label, font_family=tokens.body_font, font_size=8.5, bold=True, color=tokens.text_primary, align="center")],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=18,
            allow_overlap=True,
        )
    )

    cell_gap = 4.0
    cw = (gw - 2.0 * cell_gap) / 3.0
    ch = (gh - 2.0 * cell_gap) / 3.0

    # Render 3x3 cells (row=0 top=High Y, row=2 bottom=Low Y; col=0 left=Low X, col=2 right=High X)
    items = content.get("items") or content.get("plotted_items") or []
    cell_buckets: dict[tuple[int, int], list[dict[str, Any]]] = {(r, c): [] for r in range(3) for c in range(3)}
    for it in items:
        rx = float(it.get("x", 1))
        ry = float(it.get("y", 1))
        # Accept 0..2 indices or 1..3 indices
        c_idx = int(max(0, min(2, round(rx - 1 if rx > 2 else rx))))
        r_from_bottom = int(max(0, min(2, round(ry - 1 if ry > 2 else ry))))
        r_idx = 2 - r_from_bottom
        cell_buckets[(r_idx, c_idx)].append(it)

    for r_idx in range(3):
        # Y tick label
        ytick = y_ticks[2 - r_idx] if (2 - r_idx) < len(y_ticks) else ""
        if ytick:
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_ytick_{r_idx}",
                    kind="textbox",
                    rect=Rect(grid_area.x, gy + r_idx * (ch + cell_gap), y_pad - 12.0, ch),
                    paragraphs=[Paragraph.simple(ytick, font_family=tokens.body_font, font_size=7.8, color=tokens.text_secondary, align="right")],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=16,
                    allow_overlap=True,
                )
            )
        for c_idx in range(3):
            if r_idx == 2:
                xtick = x_ticks[c_idx] if c_idx < len(x_ticks) else ""
                if xtick:
                    elems.append(
                        ShapeIR(
                            id=f"{prefix_id}_xtick_{c_idx}",
                            kind="textbox",
                            rect=Rect(gx + c_idx * (cw + cell_gap), gy + gh + 10.0, cw, 15.0),
                            paragraphs=[Paragraph.simple(xtick, font_family=tokens.body_font, font_size=7.8, color=tokens.text_secondary, align="center")],
                            valign="top",
                            padding=(0.0, 0.0, 0.0, 0.0),
                            role="text",
                            z_index=16,
                            allow_overlap=True,
                        )
                    )

            cx = gx + c_idx * (cw + cell_gap)
            cy = gy + r_idx * (ch + cell_gap)
            score = (2 - r_idx) + c_idx  # 0 (low-low) .. 4 (high-high)

            if mode == "ge_mckinsey":
                if score >= 3:
                    cfill = tokens.surface_tint
                    zone_lbl = "INVEST / GROW"
                    zcol = tokens.accent_blue
                elif score == 2:
                    cfill = tokens.surface_subtle
                    zone_lbl = "SELECTIVITY"
                    zcol = tokens.text_secondary
                else:
                    cfill = tokens.surface_muted
                    zone_lbl = "HARVEST / DIVEST"
                    zcol = tokens.text_muted
            else:
                if score >= 3:
                    cfill = tokens.negative_bg
                    zone_lbl = "HIGH RISK"
                    zcol = tokens.negative
                elif score == 2:
                    cfill = tokens.warning_bg
                    zone_lbl = "MEDIUM RISK"
                    zcol = tokens.warning
                else:
                    cfill = tokens.positive_bg
                    zone_lbl = "LOW RISK"
                    zcol = tokens.positive

            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_cell_{r_idx}_{c_idx}",
                    kind="rect",
                    rect=Rect(cx, cy, cw, ch),
                    fill=cfill,
                    stroke=tokens.card_border,
                    stroke_width=0.6,
                    role="container",
                    z_index=11,
                    allow_overlap=False,
                )
            )
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_czone_{r_idx}_{c_idx}",
                    kind="textbox",
                    rect=Rect(cx + 5.0, cy + 4.0, cw - 10.0, 13.0),
                    paragraphs=[Paragraph.simple(zone_lbl, font_family=tokens.body_font, font_size=6.8, bold=True, color=zcol, space_after=0.0)],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=14,
                    allow_overlap=True,
                )
            )

            bucket = cell_buckets[(r_idx, c_idx)]
            py = cy + 19.0
            for bi, item in enumerate(bucket[:3]):
                pill_h = min(22.0, (ch - 24.0) / max(1, len(bucket[:3])) - 2.0)
                hl = bool(item.get("highlight", False))
                pfill = tokens.bg_dark if hl else tokens.bg_light
                pfg = contrast_text_color(pfill)
                lbl = str(item.get("label", ""))
                elems.append(
                    ShapeIR(
                        id=f"{prefix_id}_citem_{r_idx}_{c_idx}_{bi}",
                        kind="round_rect",
                        rect=Rect(cx + 6.0, py, cw - 12.0, max(14.0, pill_h)),
                        fill=pfill,
                        stroke=pfill if hl else zcol,
                        stroke_width=0.75,
                        paragraphs=[Paragraph.simple(lbl, font_family=tokens.body_font, font_size=7.6, bold=True, color=pfg, align="left", space_after=0.0)],
                        valign="middle",
                        padding=(5.0, 1.0, 4.0, 1.0),
                        role="badge",
                        z_index=18,
                        allow_overlap=True,
                    )
                )
                py += max(14.0, pill_h) + 3.0

    # Optional right-hand Mitigation / Action Sidebar
    if sb_area and sidebar:
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_sb_bg",
                kind="rect",
                rect=sb_area,
                fill=tokens.surface_subtle,
                stroke=tokens.card_border,
                stroke_width=tokens.card_border_pt,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_sb_bar",
                kind="rect",
                rect=Rect(sb_area.x, sb_area.y, sb_area.w, 3.0),
                fill=tokens.bg_dark,
                role="accent",
                z_index=15,
                allow_overlap=True,
            )
        )
        sb_title = str(sidebar.get("title") or "Mitigation & Action Plan")
        sb_items = sidebar.get("items") or sidebar.get("mitigations") or []
        sb_paras = [Paragraph.simple(sb_title, font_family=tokens.body_font, font_size=10.5, bold=True, color=tokens.text_primary, space_after=6.0)]
        for sbi in sb_items[:6]:
            if isinstance(sbi, dict):
                code = str(sbi.get("code") or sbi.get("id") or "")
                action = str(sbi.get("action") or sbi.get("text") or "")
                txt = f"{code}: {action}" if code else action
            else:
                txt = str(sbi)
            sb_paras.append(Paragraph.simple(f"•  {txt}", font_family=tokens.body_font, font_size=8.6, color=tokens.text_body, space_after=4.5, line_spacing=1.15))
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_sb_txt",
                kind="textbox",
                rect=sb_area.inset(10.0, 10.0, 10.0, 8.0),
                paragraphs=sb_paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=16,
                allow_overlap=True,
            )
        )

    return elems


# ---------------------------------------------------------------------------
# 9. TAM / SAM / SOM Concentric Circles + Bottom-Up Formula Cards
# ---------------------------------------------------------------------------


def build_tam_sam_som(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    tiers = content.get("tiers") or [
        content.get("tam") or {"code": "TAM", "title": "Total Addressable Market", "value": "$0B", "formula": ""},
        content.get("sam") or {"code": "SAM", "title": "Serviceable Addressable Market", "value": "$0B", "formula": ""},
        content.get("som") or {"code": "SOM", "title": "Serviceable Obtainable Market", "value": "$0M", "formula": ""},
    ]
    tiers = tiers[:3]

    # Left concentric circles (bottom-tangent)
    left_w = area.w * 0.42
    max_d = min(left_w - 16.0, area.h - 12.0)
    cx = area.x + left_w * 0.50
    bottom_y = area.bottom - 6.0

    diameters = [max_d, max_d * 0.66, max_d * 0.36]
    circle_fills = [
        tokens.surface_tint,
        blend_hex(tokens.accent_blue, "#FFFFFF", 0.55),
        tokens.accent_blue,
    ]
    circle_strokes = [tokens.card_border, tokens.accent_blue, tokens.bg_dark]

    card_x = area.x + left_w + 18.0
    card_w = area.right - card_x
    card_gap = 12.0
    card_h = (area.h - card_gap * (len(tiers) - 1)) / max(1, len(tiers))

    for i, tier in enumerate(tiers):
        d = diameters[min(i, len(diameters) - 1)]
        r_rect = Rect(cx - d / 2.0, bottom_y - d, d, d)
        cfill = tokens.resolve_color(tier.get("color"), circle_fills[min(i, 2)])
        cfg = contrast_text_color(cfill)
        code = str(tier.get("code") or ["TAM", "SAM", "SOM"][i])
        val = str(tier.get("value") or "")

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_circ_{i}",
                kind="ellipse",
                rect=r_rect,
                fill=cfill,
                stroke=circle_strokes[min(i, 2)],
                stroke_width=1.0,
                role="container",
                z_index=11 + i * 2,
                allow_overlap=True,
            )
        )

        # Ring label placed cleanly in top band of TAM/SAM or center of SOM
        if i < 2:
            lbl_y = r_rect.y + 10.0
            lbl_h = 34.0
        else:
            lbl_y = r_rect.cy - 18.0
            lbl_h = 36.0
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_clbl_{i}",
                kind="textbox",
                rect=Rect(cx - d * 0.42, lbl_y, d * 0.84, lbl_h),
                paragraphs=[
                    Paragraph.simple(code, font_family=tokens.body_font, font_size=8.5, bold=True, color=cfg, align="center", space_after=0.0),
                    Paragraph.simple(val, font_family=tokens.display_font, font_size=12.0 if i == 2 else 11.0, bold=True, color=cfg, align="center", space_after=0.0),
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=12 + i * 2,
                allow_overlap=True,
            )
        )

        # Right-side valuation & bottom-up methodology card
        cy_card = area.y + i * (card_h + card_gap)
        crect = Rect(card_x, cy_card, card_w, card_h)
        is_som = i == len(tiers) - 1
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_card_{i}",
                kind="rect",
                rect=crect,
                fill=tokens.surface_tint if is_som else tokens.surface_subtle,
                stroke=tokens.accent_blue if is_som else tokens.card_border,
                stroke_width=1.2 if is_som else tokens.card_border_pt,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_cbar_{i}",
                kind="rect",
                rect=Rect(crect.x, crect.y, 4.0, crect.h),
                fill=cfill if i == 2 else (tokens.accent_cyan if i == 1 else tokens.bg_dark),
                role="accent",
                z_index=15,
                allow_overlap=True,
            )
        )

        # Horizontal leader line from circle top/right to card left edge
        anchor_x = cx + (d / 2.0) * 0.55 if i < 2 else r_rect.right
        anchor_y = r_rect.y + 22.0 if i < 2 else r_rect.cy
        elems.append(
            LineIR(
                id=f"{prefix_id}_lead_{i}",
                x1=anchor_x,
                y1=anchor_y,
                x2=crect.x,
                y2=crect.cy,
                color=tokens.rule_axis,
                width=0.9,
                dash="dash",
                end_arrow=True,
                role="connector",
                z_index=19,
            )
        )

        title = str(tier.get("title") or "")
        formula = str(tier.get("formula") or tier.get("description") or "")
        share = str(tier.get("share") or "").strip()
        val_line = f"{val}  ({share})" if share else val
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ctxt_{i}",
                kind="textbox",
                rect=crect.inset(14.0, 8.0, 10.0, 6.0),
                paragraphs=[
                    Paragraph(
                        runs=[
                            TextRun(text=f"{code}  —  ", font_family=tokens.body_font, font_size=10.0, bold=True, color=tokens.accent_blue if is_som else tokens.text_primary),
                            TextRun(text=title, font_family=tokens.body_font, font_size=10.0, bold=True, color=tokens.text_primary),
                        ],
                        space_after=2.0,
                    ),
                    Paragraph.simple(val_line, font_family=tokens.display_font, font_size=18.0, bold=True, color=tokens.accent_blue if is_som else tokens.bg_dark, space_after=3.0),
                    Paragraph.simple(formula, font_family=tokens.body_font, font_size=8.8, color=tokens.text_body, space_after=0.0, line_spacing=1.15),
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=16,
                allow_overlap=True,
            )
        )

    return elems


# ---------------------------------------------------------------------------
# 10. Conversion / Screening Funnel
# ---------------------------------------------------------------------------


def build_funnel(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    stages: list[dict[str, Any]] = content.get("stages", [])
    if not stages:
        return elems

    n = len(stages)
    conv_w = area.w * 0.14
    funnel_w = area.w * 0.44
    driver_w = area.w - conv_w - funnel_w - 20.0
    funnel_x = area.x + conv_w + 8.0
    driver_x = funnel_x + funnel_w + 12.0

    row_gap = 8.0
    row_h = (area.h - row_gap * (n - 1)) / n
    seq = tokens.chart_sequential

    for i, st in enumerate(stages):
        ry = area.y + i * (row_h + row_gap)
        ratio = max(0.36, 1.0 - (i / max(1, n - 1)) * 0.58) if n > 1 else 1.0
        if "width_ratio" in st:
            ratio = max(0.30, min(1.0, float(st["width_ratio"])))
        bw = funnel_w * ratio
        bx = funnel_x + (funnel_w - bw) / 2.0
        fill = tokens.resolve_color(st.get("color"), seq[min(i, len(seq) - 1)])
        fg = contrast_text_color(fill)

        label = str(st.get("label") or st.get("title") or f"Stage {i + 1}")
        metric = str(st.get("metric") or st.get("value") or "")
        conv = str(st.get("conversion") or st.get("rate") or "").strip()
        driver = str(st.get("driver") or st.get("insight") or "").strip()

        if conv:
            is_drop = "-" in conv or "drop" in conv.lower() or "bottleneck" in str(st.get("tone", "")).lower()
            cbg = tokens.negative_bg if is_drop else tokens.surface_tint
            cfg = tokens.negative if is_drop else tokens.accent_blue
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_fconv_{i}",
                    kind="round_rect",
                    rect=Rect(area.x, ry + (row_h - 24.0) / 2.0, conv_w, 24.0),
                    fill=cbg,
                    stroke=cfg,
                    stroke_width=0.75,
                    paragraphs=[Paragraph.simple(conv, font_family=tokens.body_font, font_size=8.2, bold=True, color=cfg, align="center", space_after=0.0)],
                    valign="middle",
                    padding=(2.0, 1.0, 2.0, 1.0),
                    role="badge",
                    z_index=16,
                    allow_overlap=False,
                )
            )

        bar_paras = [Paragraph.simple(label, font_family=tokens.body_font, font_size=9.5, bold=True, color=fg, align="center", space_after=1.0)]
        if metric:
            bar_paras.append(Paragraph.simple(metric, font_family=tokens.display_font, font_size=12.0, bold=True, color=fg, align="center", space_after=0.0))

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_fbar_{i}",
                kind="round_rect",
                rect=Rect(bx, ry, bw, row_h),
                fill=fill,
                paragraphs=bar_paras,
                valign="middle",
                padding=(6.0, 2.0, 6.0, 2.0),
                role="container",
                z_index=14,
                allow_overlap=False,
            )
        )

        if driver:
            drect = Rect(driver_x, ry, driver_w, row_h)
            elems.append(
                LineIR(
                    id=f"{prefix_id}_ftick_{i}",
                    x1=bx + bw,
                    y1=ry + row_h / 2.0,
                    x2=drect.x,
                    y2=drect.cy,
                    color=tokens.rule_subtle,
                    width=0.9,
                    dash="dash",
                    role="connector",
                    z_index=13,
                )
            )
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_fdrv_{i}",
                    kind="rect",
                    rect=drect,
                    fill=tokens.surface_subtle,
                    stroke=tokens.card_border,
                    stroke_width=tokens.card_border_pt,
                    paragraphs=[Paragraph.simple(driver, font_family=tokens.body_font, font_size=8.6, color=tokens.text_body, align="left", space_after=0.0, line_spacing=1.14)],
                    valign="middle",
                    padding=(8.0, 4.0, 8.0, 4.0),
                    role="container",
                    z_index=14,
                    allow_overlap=False,
                )
            )

    return elems


# ---------------------------------------------------------------------------
# 11. SWOT + TOWS Action Strip
# ---------------------------------------------------------------------------


def build_swot_tows(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    tows = content.get("tows") or []
    tows_h = 68.0 if tows else 0.0
    grid_h = area.h - (tows_h + 10.0 if tows else 0.0)

    col_hdr_h = 20.0
    row_hdr_w = 26.0
    gap = 8.0
    gx = area.x + row_hdr_w + gap
    gy = area.y + col_hdr_h + 4.0
    qw = (area.w - row_hdr_w - gap * 2.0) / 2.0
    qh = (grid_h - col_hdr_h - 4.0 - gap) / 2.0

    # Top Helpful / Harmful banners
    for ci, (lbl, bg, fg) in enumerate(
        [("HELPFUL TO OBJECTIVE", tokens.positive_bg, tokens.positive), ("HARMFUL TO OBJECTIVE", tokens.negative_bg, tokens.negative)]
    ):
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_chdr_{ci}",
                kind="rect",
                rect=Rect(gx + ci * (qw + gap), area.y, qw, col_hdr_h),
                fill=bg,
                paragraphs=[Paragraph.simple(lbl, font_family=tokens.body_font, font_size=8.0, bold=True, color=fg, align="center", space_after=0.0)],
                valign="middle",
                padding=(2.0, 0.0, 2.0, 0.0),
                role="chrome",
                z_index=14,
                allow_overlap=False,
            )
        )

    # Left Internal / External labels
    for ri, lbl in enumerate(["INT", "EXT"]):
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_rhdr_{ri}",
                kind="rect",
                rect=Rect(area.x, gy + ri * (qh + gap), row_hdr_w, qh),
                fill=tokens.bg_dark,
                paragraphs=[Paragraph.simple(lbl, font_family=tokens.body_font, font_size=8.0, bold=True, color=tokens.text_inverse, align="center", space_after=0.0)],
                valign="middle",
                padding=(1.0, 0.0, 1.0, 0.0),
                role="chrome",
                z_index=14,
                allow_overlap=False,
            )
        )

    quads = [
        ("strengths", "Strengths (S)", 0, 0, tokens.positive),
        ("weaknesses", "Weaknesses (W)", 0, 1, tokens.warning),
        ("opportunities", "Opportunities (O)", 1, 0, tokens.accent_blue),
        ("threats", "Threats (T)", 1, 1, tokens.negative),
    ]
    for key, default_title, ri, ci, acc in quads:
        qrect = Rect(gx + ci * (qw + gap), gy + ri * (qh + gap), qw, qh)
        raw_q = content.get(key)
        if isinstance(raw_q, list):
            qtitle = default_title
            qitems = [str(x) for x in raw_q]
        elif isinstance(raw_q, dict):
            qtitle = str(raw_q.get("title") or default_title)
            qitems = [str(x) for x in (raw_q.get("items") or raw_q.get("bullets") or [])]
        else:
            qtitle = default_title
            qitems = []

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_qbg_{key}",
                kind="rect",
                rect=qrect,
                fill=tokens.surface_subtle,
                stroke=tokens.card_border,
                stroke_width=tokens.card_border_pt,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_qbar_{key}",
                kind="rect",
                rect=Rect(qrect.x, qrect.y, qrect.w, 3.0),
                fill=acc,
                role="accent",
                z_index=15,
                allow_overlap=True,
            )
        )
        paras = [Paragraph.simple(qtitle, font_family=tokens.body_font, font_size=10.5, bold=True, color=tokens.text_primary, space_after=4.0)]
        for b in qitems[:4]:
            paras.append(Paragraph.simple(f"•  {b}", font_family=tokens.body_font, font_size=8.6, color=tokens.text_body, space_after=2.5, line_spacing=1.14))
        elems.append(
            ShapeIR(
                id=f"{prefix_id}_qtxt_{key}",
                kind="textbox",
                rect=qrect.inset(8.0, 7.0, 8.0, 5.0),
                paragraphs=paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=16,
                allow_overlap=True,
            )
        )

    if tows:
        ty = area.y + grid_h + 10.0
        nt = len(tows)
        tw = (area.w - gap * (nt - 1)) / nt
        for ti, titem in enumerate(tows):
            trect = Rect(area.x + ti * (tw + gap), ty, tw, tows_h)
            code = str(titem.get("code") or f"S{ti + 1}")
            action = str(titem.get("action") or titem.get("title") or "")
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_tows_{ti}",
                    kind="rect",
                    rect=trect,
                    fill=tokens.surface_tint,
                    stroke=tokens.accent_blue,
                    stroke_width=0.75,
                    paragraphs=[
                        Paragraph.simple(f"TOWS: {code}", font_family=tokens.body_font, font_size=8.2, bold=True, color=tokens.accent_blue, space_after=2.0),
                        Paragraph.simple(action, font_family=tokens.body_font, font_size=8.4, color=tokens.text_primary, space_after=0.0, line_spacing=1.12),
                    ],
                    valign="top",
                    padding=(7.0, 5.0, 7.0, 4.0),
                    role="container",
                    z_index=14,
                    allow_overlap=False,
                )
            )

    return elems


# ---------------------------------------------------------------------------
# 12. Business Model Canvas (9-Block Osterwalder Grid)
# ---------------------------------------------------------------------------


def _bmc_block(
    elems: list[SlideElement],
    bid: str,
    rect: Rect,
    title: str,
    raw: Any,
    tokens: DesignTokens,
    *,
    focal: bool = False,
) -> None:
    items = [str(x) for x in (raw.get("items", []) if isinstance(raw, dict) else (raw or []))]
    fill = tokens.surface_tint if focal else tokens.surface_subtle
    border = tokens.accent_blue if focal else tokens.card_border
    elems.append(
        ShapeIR(
            id=f"{bid}_bg",
            kind="rect",
            rect=rect,
            fill=fill,
            stroke=border,
            stroke_width=1.2 if focal else tokens.card_border_pt,
            role="container",
            z_index=12,
            allow_overlap=False,
        )
    )
    elems.append(
        ShapeIR(
            id=f"{bid}_bar",
            kind="rect",
            rect=Rect(rect.x, rect.y, rect.w, 3.0),
            fill=tokens.accent_blue if focal else tokens.bg_dark,
            role="accent",
            z_index=15,
            allow_overlap=True,
        )
    )
    paras = [Paragraph.simple(title, font_family=tokens.body_font, font_size=9.2, bold=True, color=tokens.accent_blue if focal else tokens.text_primary, space_after=3.5)]
    for it in items[:5]:
        paras.append(Paragraph.simple(f"•  {it}", font_family=tokens.body_font, font_size=7.9, color=tokens.text_body, space_after=2.0, line_spacing=1.12))
    elems.append(
        ShapeIR(
            id=f"{bid}_txt",
            kind="textbox",
            rect=rect.inset(6.0, 6.0, 6.0, 4.0),
            paragraphs=paras,
            valign="top",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=16,
            allow_overlap=True,
        )
    )


def build_business_model_canvas(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    blocks = content.get("blocks") if isinstance(content.get("blocks"), dict) else content
    gap = 6.0
    top_h = area.h * 0.67
    bot_y = area.y + top_h + gap
    bot_h = area.bottom - bot_y
    col_w = (area.w - gap * 4.0) / 5.0
    half_h = (top_h - gap) / 2.0

    # 5 upper columns
    _bmc_block(elems, f"{prefix_id}_kp", Rect(area.x, area.y, col_w, top_h), "Key Partners", blocks.get("key_partners"), tokens)
    _bmc_block(elems, f"{prefix_id}_ka", Rect(area.x + (col_w + gap), area.y, col_w, half_h), "Key Activities", blocks.get("key_activities"), tokens)
    _bmc_block(elems, f"{prefix_id}_kr", Rect(area.x + (col_w + gap), area.y + half_h + gap, col_w, half_h), "Key Resources", blocks.get("key_resources"), tokens)
    _bmc_block(elems, f"{prefix_id}_vp", Rect(area.x + 2.0 * (col_w + gap), area.y, col_w, top_h), "Value Propositions", blocks.get("value_propositions"), tokens, focal=True)
    _bmc_block(elems, f"{prefix_id}_cr", Rect(area.x + 3.0 * (col_w + gap), area.y, col_w, half_h), "Customer Relationships", blocks.get("customer_relationships"), tokens)
    _bmc_block(elems, f"{prefix_id}_ch", Rect(area.x + 3.0 * (col_w + gap), area.y + half_h + gap, col_w, half_h), "Channels", blocks.get("channels"), tokens)
    _bmc_block(elems, f"{prefix_id}_cs", Rect(area.x + 4.0 * (col_w + gap), area.y, col_w, top_h), "Customer Segments", blocks.get("customer_segments"), tokens)

    # 2 bottom blocks
    bot_w = (area.w - gap) / 2.0
    _bmc_block(elems, f"{prefix_id}_cost", Rect(area.x, bot_y, bot_w, bot_h), "Cost Structure", blocks.get("cost_structure"), tokens)
    _bmc_block(elems, f"{prefix_id}_rev", Rect(area.x + bot_w + gap, bot_y, bot_w, bot_h), "Revenue Streams", blocks.get("revenue_streams"), tokens, focal=True)
    return elems


# ---------------------------------------------------------------------------
# 13. Ishikawa / Fishbone Root-Cause Diagram
# ---------------------------------------------------------------------------


def build_fishbone(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    elems: list[SlideElement] = []
    effect = str(content.get("effect") or content.get("problem") or "Core Problem")
    categories: list[dict[str, Any]] = content.get("categories", [])[:6]
    if not categories:
        return elems

    head_w = area.w * 0.19
    head_h = 84.0
    head_rect = Rect(area.right - head_w, area.cy - head_h / 2.0, head_w, head_h)
    elems.append(
        ShapeIR(
            id=f"{prefix_id}_head",
            kind="round_rect",
            rect=head_rect,
            fill=tokens.bg_dark,
            paragraphs=[
                Paragraph.simple("PROBLEM / EFFECT", font_family=tokens.body_font, font_size=7.5, bold=True, color=tokens.accent_on_dark, align="center", space_after=3.0),
                Paragraph.simple(effect, font_family=tokens.body_font, font_size=10.5, bold=True, color=tokens.text_inverse, align="center", space_after=0.0),
            ],
            valign="middle",
            padding=(8.0, 6.0, 8.0, 6.0),
            role="container",
            z_index=18,
            allow_overlap=False,
        )
    )

    # Central horizontal spine
    spine_y = area.cy
    elems.append(
        LineIR(
            id=f"{prefix_id}_spine",
            x1=area.x + 6.0,
            y1=spine_y,
            x2=head_rect.x - 4.0,
            y2=spine_y,
            color=tokens.bg_dark,
            width=2.5,
            end_arrow=True,
            role="connector",
            z_index=19,
        )
    )

    top_cats = categories[: (len(categories) + 1) // 2]
    bot_cats = categories[(len(categories) + 1) // 2 :]
    spine_span = head_rect.x - 18.0 - area.x
    card_gap = 12.0
    spine_gap = 20.0
    card_h = (area.h / 2.0) - spine_gap

    for is_top, group in ((True, top_cats), (False, bot_cats)):
        if not group:
            continue
        m = len(group)
        cw = (spine_span - card_gap * (m - 1)) / m
        cy = area.y if is_top else (spine_y + spine_gap)
        for idx, cat in enumerate(group):
            cx = area.x + idx * (cw + card_gap)
            crect = Rect(cx, cy, cw, card_h)
            name = str(cat.get("name") or cat.get("title") or f"Cause {idx + 1}")
            causes = [str(c) for c in (cat.get("causes") or cat.get("items") or [])][:4]
            fill_hdr = tokens.accent_blue if (idx == 0 and is_top) else tokens.bg_dark

            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_fcard_{is_top}_{idx}",
                    kind="rect",
                    rect=crect,
                    fill=tokens.surface_subtle,
                    stroke=tokens.card_border,
                    stroke_width=tokens.card_border_pt,
                    role="container",
                    z_index=12,
                    allow_overlap=False,
                )
            )
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_fhdr_{is_top}_{idx}",
                    kind="rect",
                    rect=Rect(crect.x, crect.y, crect.w, 22.0),
                    fill=fill_hdr,
                    paragraphs=[Paragraph.simple(name, font_family=tokens.body_font, font_size=9.2, bold=True, color=tokens.text_inverse, align="center", space_after=0.0)],
                    valign="middle",
                    padding=(4.0, 1.0, 4.0, 1.0),
                    role="container",
                    z_index=15,
                    allow_overlap=True,
                )
            )
            cparas = [
                Paragraph.simple(f"•  {c}", font_family=tokens.body_font, font_size=8.2, color=tokens.text_body, space_after=2.5, line_spacing=1.14)
                for c in causes
            ]
            elems.append(
                ShapeIR(
                    id=f"{prefix_id}_fcauses_{is_top}_{idx}",
                    kind="textbox",
                    rect=Rect(crect.x + 6.0, crect.y + 25.0, crect.w - 12.0, max(16.0, crect.h - 28.0)),
                    paragraphs=cparas,
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=16,
                    allow_overlap=True,
                )
            )
            # Angled rib from card edge toward the right along the spine
            rib_x1 = crect.cx
            rib_y1 = crect.bottom if is_top else crect.y
            rib_x2 = min(head_rect.x - 14.0, crect.cx + 18.0)
            elems.append(
                LineIR(
                    id=f"{prefix_id}_frib_{is_top}_{idx}",
                    x1=rib_x1,
                    y1=rib_y1,
                    x2=rib_x2,
                    y2=spine_y,
                    color=tokens.accent_blue,
                    width=1.4,
                    end_arrow=True,
                    role="connector",
                    z_index=17,
                )
            )

    return elems


# ---------------------------------------------------------------------------
# 14. Hub-and-Spoke (McKinsey 7S / Stakeholder Map / Core Ecosystem)
# ---------------------------------------------------------------------------


def _box_edge_point(rect: Rect, target_x: float, target_y: float) -> tuple[float, float]:
    """Return point on rect perimeter along ray from rect center toward (target_x, target_y)."""
    dx = target_x - rect.cx
    dy = target_y - rect.cy
    if abs(dx) < 1e-6 and abs(dy) < 1e-6:
        return (rect.cx, rect.cy)
    hw = rect.w / 2.0
    hh = rect.h / 2.0
    scale_x = abs(dx) / hw if hw > 0 else 1e9
    scale_y = abs(dy) / hh if hh > 0 else 1e9
    s = max(scale_x, scale_y, 1e-6)
    return (rect.cx + dx / s, rect.cy + dy / s)


def build_hub_and_spoke(
    prefix_id: str,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> list[SlideElement]:
    import math

    elems: list[SlideElement] = []
    center = content.get("center") or {"title": "Shared Values", "detail": "Core Strategic Alignment"}
    nodes: list[dict[str, Any]] = (content.get("nodes") or content.get("spokes") or [])[:8]
    if not nodes:
        return elems

    hub_w = 152.0
    hub_h = 84.0
    hub_rect = Rect(area.cx - hub_w / 2.0, area.cy - hub_h / 2.0, hub_w, hub_h)

    n = len(nodes)
    node_w = 166.0 if n <= 6 else 148.0
    node_h = 74.0 if n <= 6 else 64.0
    rx = max(hub_w / 2.0 + node_w / 2.0 + 28.0, (area.w - node_w) / 2.0 - 4.0)
    ry = max(hub_h / 2.0 + node_h / 2.0 + 18.0, (area.h - node_h) / 2.0 - 2.0)

    for idx, nd in enumerate(nodes):
        angle = -math.pi / 2.0 + (2.0 * math.pi * idx) / n
        nx = area.cx + rx * math.cos(angle) - node_w / 2.0
        ny = area.cy + ry * math.sin(angle) - node_h / 2.0
        nrect = Rect(
            max(area.x, min(area.right - node_w, nx)),
            max(area.y, min(area.bottom - node_h, ny)),
            node_w,
            node_h,
        )

        # Edge-to-edge spoke connector (stops at borders, never crosses text)
        hx, hy = _box_edge_point(hub_rect, nrect.cx, nrect.cy)
        sx, sy = _box_edge_point(nrect, hub_rect.cx, hub_rect.cy)
        elems.append(
            LineIR(
                id=f"{prefix_id}_spoke_{idx}",
                x1=hx,
                y1=hy,
                x2=sx,
                y2=sy,
                color=tokens.accent_blue if nd.get("highlight") else tokens.rule_axis,
                width=1.4 if nd.get("highlight") else 1.0,
                role="connector",
                z_index=11,
            )
        )

        hl = bool(nd.get("highlight", False))
        tag = str(nd.get("category") or nd.get("tag") or "").strip()
        title = str(nd.get("title") or f"Node {idx + 1}")
        detail = str(nd.get("detail") or nd.get("description") or "")

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ndbg_{idx}",
                kind="round_rect",
                rect=nrect,
                fill=tokens.surface_tint if hl else tokens.surface_subtle,
                stroke=tokens.accent_blue if hl else tokens.card_border,
                stroke_width=1.1 if hl else tokens.card_border_pt,
                role="container",
                z_index=14,
                allow_overlap=False,
            )
        )
        nparas = []
        if tag:
            nparas.append(Paragraph.simple(tag.upper(), font_family=tokens.body_font, font_size=6.8, bold=True, color=tokens.accent_blue, space_after=1.0))
        nparas.append(Paragraph.simple(title, font_family=tokens.body_font, font_size=9.5, bold=True, color=tokens.text_primary, space_after=2.0))
        if detail:
            nparas.append(Paragraph.simple(detail, font_family=tokens.body_font, font_size=7.9, color=tokens.text_body, space_after=0.0, line_spacing=1.12))

        elems.append(
            ShapeIR(
                id=f"{prefix_id}_ndtxt_{idx}",
                kind="textbox",
                rect=nrect.inset(7.0, 5.0, 7.0, 4.0),
                paragraphs=nparas,
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=16,
                allow_overlap=True,
            )
        )

    # Central hub drawn on top
    c_title = str(center.get("title") or "Core")
    c_detail = str(center.get("detail") or center.get("subtitle") or "")
    c_paras = [Paragraph.simple(c_title, font_family=tokens.body_font, font_size=11.0, bold=True, color=tokens.text_inverse, align="center", space_after=2.0)]
    if c_detail:
        c_paras.append(Paragraph.simple(c_detail, font_family=tokens.body_font, font_size=8.0, color=tokens.text_inverse_muted, align="center", space_after=0.0))

    elems.append(
        ShapeIR(
            id=f"{prefix_id}_hub",
            kind="round_rect",
            rect=hub_rect,
            fill=tokens.bg_dark,
            stroke=tokens.accent_blue,
            stroke_width=1.5,
            paragraphs=c_paras,
            valign="middle",
            padding=(8.0, 6.0, 8.0, 6.0),
            role="container",
            z_index=20,
            allow_overlap=False,
        )
    )
    return elems
