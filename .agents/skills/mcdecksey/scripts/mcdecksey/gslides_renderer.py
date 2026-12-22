"""Dual Google Slides compiler: Official REST batchUpdate JSON + gslides mutate batch CLI JSON."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from .ir import (
    DeckIR,
    ImageIR,
    LineIR,
    NativePptxChartIR,
    Paragraph,
    Rect,
    ShapeIR,
    SlideElement,
    TableIR,
)
from .tokens import hex_to_rgb_float, normalize_hex

_GSLIDES_SHAPE_TYPE = {
    "rect": "RECTANGLE",
    "round_rect": "ROUND_RECTANGLE",
    "ellipse": "ELLIPSE",
    "pentagon": "PENTAGON",
    "chevron": "CHEVRON",
    "diamond": "DIAMOND",
    "right_arrow": "RIGHT_ARROW",
    "pie": "PIE",
    "textbox": "TEXT_BOX",
}

_CLI_SHAPE_TYPE = {
    "rect": "RECTANGLE",
    "round_rect": "ROUND_RECTANGLE",
    "ellipse": "ELLIPSE",
    "pentagon": "PENTAGON",
    "chevron": "CHEVRON",
    "diamond": "DIAMOND",
    "right_arrow": "RIGHT_ARROW",
    "pie": "PIE",
}

_GSLIDES_ALIGN = {
    "left": "START",
    "center": "CENTER",
    "right": "END",
}

_GSLIDES_VALIGN = {
    "top": "TOP",
    "middle": "MIDDLE",
    "bottom": "BOTTOM",
}

_GSLIDES_DASH = {
    "solid": "SOLID",
    "dash": "DASH",
    "dot": "DOT",
}


def _r(val: float) -> float:
    return round(float(val), 2)


def _clamp_rect(rect: Rect, sx: float, sy: float, max_w: float = 720.0, max_h: float = 405.0) -> Rect:
    """Scale PowerPoint rect into Google Slides 720x405 pt space and clamp safely inside bounds."""
    x = max(0.0, min(max_w - 1.0, rect.x * sx))
    y = max(0.0, min(max_h - 1.0, rect.y * sy))
    w = max(1.0, min(max_w - x, rect.w * sx))
    h = max(1.0, min(max_h - y, rect.h * sy))
    return Rect(_r(x), _r(y), _r(w), _r(h))


def _clamp_pt(x: float, y: float, sx: float, sy: float, max_w: float = 720.0, max_h: float = 405.0) -> tuple[float, float]:
    return (
        _r(max(0.0, min(max_w, x * sx))),
        _r(max(0.0, min(max_h, y * sy))),
    )


def _safe_obj_id(raw: str) -> str:
    """Generate a valid Google Slides objectId (5..50 alphanumeric/underscore chars)."""
    cleaned = "".join(ch if (ch.isalnum() or ch == "_") else "_" for ch in raw)
    if len(cleaned) < 5:
        cleaned = f"mc_{cleaned}_01"
    if len(cleaned) > 48:
        cleaned = cleaned[:48]
    return cleaned


def _expand_for_gslides(elements: list[SlideElement]) -> list[ShapeIR | LineIR | TableIR]:
    """Replace NativePptxChartIR with its crisp native vector gslides_elements."""
    out: list[ShapeIR | LineIR | TableIR] = []
    for elem in elements:
        if isinstance(elem, NativePptxChartIR):
            out.extend(elem.gslides_elements)
        else:
            out.append(elem)
    return out


# ---------------------------------------------------------------------------
# 1. Official Google Slides REST API presentations.batchUpdate JSON
# ---------------------------------------------------------------------------


def _rest_shape_requests(
    page_id: str,
    elem: ShapeIR,
    sx: float,
    sy: float,
    fs: float,
    used_ids: set[str],
) -> list[dict[str, Any]]:
    reqs: list[dict[str, Any]] = []
    oid = _unique_id(f"{page_id}_{elem.id}", used_ids)
    rect = _clamp_rect(elem.rect, sx, sy)
    stype = _GSLIDES_SHAPE_TYPE.get(elem.kind, "RECTANGLE")

    reqs.append(
        {
            "createShape": {
                "objectId": oid,
                "shapeType": stype,
                "elementProperties": {
                    "pageObjectId": page_id,
                    "size": {
                        "width": {"magnitude": rect.w, "unit": "PT"},
                        "height": {"magnitude": rect.h, "unit": "PT"},
                    },
                    "transform": {
                        "scaleX": 1.0,
                        "scaleY": 1.0,
                        "translateX": rect.x,
                        "translateY": rect.y,
                        "unit": "PT",
                    },
                },
            }
        }
    )

    # Shape fill, outline, vertical alignment, zero shadow
    shape_props: dict[str, Any] = {
        "contentAlignment": _GSLIDES_VALIGN.get(elem.valign, "TOP"),
    }
    fields: list[str] = ["contentAlignment"]

    if elem.fill:
        shape_props["shapeBackgroundFill"] = {
            "propertyState": "RENDERED",
            "solidFill": {"color": {"rgbColor": hex_to_rgb_float(elem.fill)}, "alpha": 1.0},
        }
        fields.append("shapeBackgroundFill.solidFill.color")
    else:
        shape_props["shapeBackgroundFill"] = {"propertyState": "NOT_RENDERED"}
        fields.append("shapeBackgroundFill.propertyState")

    if elem.stroke and elem.stroke_width > 0:
        shape_props["outline"] = {
            "propertyState": "RENDERED",
            "outlineFill": {"solidFill": {"color": {"rgbColor": hex_to_rgb_float(elem.stroke)}, "alpha": 1.0}},
            "weight": {"magnitude": max(0.35, _r(elem.stroke_width * fs)), "unit": "PT"},
            "dashStyle": _GSLIDES_DASH.get(elem.stroke_dash, "SOLID"),
        }
        fields.extend(["outline.outlineFill.solidFill.color", "outline.weight", "outline.dashStyle"])
    else:
        shape_props["outline"] = {"propertyState": "NOT_RENDERED"}
        fields.append("outline.propertyState")

    reqs.append(
        {
            "updateShapeProperties": {
                "objectId": oid,
                "shapeProperties": shape_props,
                "fields": ",".join(fields),
            }
        }
    )

    if elem.paragraphs:
        reqs.extend(_rest_text_requests(oid, elem.paragraphs, fs))
    return reqs


def _rest_text_requests(oid: str, paragraphs: list[Paragraph], fs: float) -> list[dict[str, Any]]:
    reqs: list[dict[str, Any]] = []
    full_lines: list[str] = []
    para_ranges: list[tuple[int, int, Paragraph]] = []
    run_ranges: list[tuple[int, int, Any]] = []

    cursor = 0
    for pi, para in enumerate(paragraphs):
        p_start = cursor
        for run in para.runs:
            txt = run.text or ""
            r_start = cursor
            cursor += len(txt)
            if cursor > r_start:
                run_ranges.append((r_start, cursor, run))
            full_lines.append(txt)
        if pi < len(paragraphs) - 1:
            full_lines.append("\n")
            cursor += 1
        para_ranges.append((p_start, max(p_start + 1, cursor), para))

    full_text = "".join(full_lines)
    if not full_text:
        return reqs

    reqs.append({"insertText": {"objectId": oid, "insertionIndex": 0, "text": full_text}})

    for r_start, r_end, run in run_ranges:
        reqs.append(
            {
                "updateTextStyle": {
                    "objectId": oid,
                    "textRange": {"type": "FIXED_RANGE", "startIndex": r_start, "endIndex": r_end},
                    "style": {
                        "fontFamily": run.font_family,
                        "fontSize": {"magnitude": max(5.5, _r(run.font_size * fs)), "unit": "PT"},
                        "bold": bool(run.bold),
                        "italic": bool(run.italic),
                        "foregroundColor": {"opaqueColor": {"rgbColor": hex_to_rgb_float(run.color)}},
                    },
                    "fields": "fontFamily,fontSize,bold,italic,foregroundColor",
                }
            }
        )

    for p_start, p_end, para in para_ranges:
        p_end_clamped = min(p_end, len(full_text))
        if p_start >= p_end_clamped:
            continue
        reqs.append(
            {
                "updateParagraphStyle": {
                    "objectId": oid,
                    "textRange": {"type": "FIXED_RANGE", "startIndex": p_start, "endIndex": p_end_clamped},
                    "style": {
                        "alignment": _GSLIDES_ALIGN.get(para.align, "START"),
                        "spaceBelow": {"magnitude": _r(para.space_after * fs), "unit": "PT"},
                        "lineSpacing": _r(para.line_spacing * 100.0),
                    },
                    "fields": "alignment,spaceBelow,lineSpacing",
                }
            }
        )
    return reqs


def _rest_line_requests(
    page_id: str,
    elem: LineIR,
    sx: float,
    sy: float,
    fs: float,
    used_ids: set[str],
) -> list[dict[str, Any]]:
    oid = _unique_id(f"{page_id}_{elem.id}", used_ids)
    x1, y1 = _clamp_pt(elem.x1, elem.y1, sx, sy)
    x2, y2 = _clamp_pt(elem.x2, elem.y2, sx, sy)
    dx = x2 - x1
    dy = y2 - y1
    length = max(1.0, math.hypot(dx, dy))
    # Google Slides createLine uses bounding box size + transform; keep width/height >= 0.5pt
    # and orient via scaleX/scaleY signs when needed so endpoints match (x1,y1)->(x2,y2).
    if abs(dy) < 0.01:
        w, h = max(1.0, abs(dx)), 0.5
        tx = min(x1, x2)
        ty = y1
        sc_x = 1.0 if dx >= 0 else -1.0
        sc_y = 1.0
        if sc_x < 0:
            tx = x1
    elif abs(dx) < 0.01:
        w, h = 0.5, max(1.0, abs(dy))
        tx = x1
        ty = min(y1, y2)
        sc_x = 1.0
        sc_y = 1.0 if dy >= 0 else -1.0
        if sc_y < 0:
            ty = y1
    else:
        w, h = max(1.0, abs(dx)), max(1.0, abs(dy))
        tx = x1
        ty = y1
        sc_x = 1.0 if dx >= 0 else -1.0
        sc_y = 1.0 if dy >= 0 else -1.0

    # Keep line bounding box strictly inside [0..720] x [0..405]
    if sc_x > 0 and tx + w > 720.0:
        w = max(0.5, 720.0 - tx)
    if sc_y > 0 and ty + h > 405.0:
        h = max(0.5, 405.0 - ty)
    if sc_x < 0 and tx - w < 0.0:
        w = max(0.5, tx)
    if sc_y < 0 and ty - h < 0.0:
        h = max(0.5, ty)

    _ = length
    line_props: dict[str, Any] = {
        "lineFill": {"solidFill": {"color": {"rgbColor": hex_to_rgb_float(elem.color)}, "alpha": 1.0}},
        "weight": {"magnitude": max(0.4, _r(elem.width * fs)), "unit": "PT"},
        "dashStyle": _GSLIDES_DASH.get(elem.dash, "SOLID"),
    }
    fields = ["lineFill.solidFill.color", "weight", "dashStyle"]
    if elem.start_arrow:
        line_props["startArrow"] = "FILL_ARROW"
        fields.append("startArrow")
    if elem.end_arrow:
        line_props["endArrow"] = "FILL_ARROW"
        fields.append("endArrow")

    return [
        {
            "createLine": {
                "objectId": oid,
                "lineCategory": "STRAIGHT",
                "elementProperties": {
                    "pageObjectId": page_id,
                    "size": {
                        "width": {"magnitude": _r(w), "unit": "PT"},
                        "height": {"magnitude": _r(h), "unit": "PT"},
                    },
                    "transform": {
                        "scaleX": sc_x,
                        "scaleY": sc_y,
                        "translateX": _r(tx),
                        "translateY": _r(ty),
                        "unit": "PT",
                    },
                },
            }
        },
        {
            "updateLineProperties": {
                "objectId": oid,
                "lineProperties": line_props,
                "fields": ",".join(fields),
            }
        },
    ]


def _rest_table_requests(
    page_id: str,
    elem: TableIR,
    sx: float,
    sy: float,
    fs: float,
    used_ids: set[str],
) -> list[dict[str, Any]]:
    reqs: list[dict[str, Any]] = []
    n_rows = len(elem.rows)
    n_cols = len(elem.col_widths)
    if n_rows == 0 or n_cols == 0:
        return reqs

    oid = _unique_id(f"{page_id}_{elem.id}", used_ids)
    rect = _clamp_rect(elem.rect, sx, sy)

    reqs.append(
        {
            "createTable": {
                "objectId": oid,
                "rows": n_rows,
                "columns": n_cols,
                "elementProperties": {
                    "pageObjectId": page_id,
                    "size": {
                        "width": {"magnitude": rect.w, "unit": "PT"},
                        "height": {"magnitude": rect.h, "unit": "PT"},
                    },
                    "transform": {
                        "scaleX": 1.0,
                        "scaleY": 1.0,
                        "translateX": rect.x,
                        "translateY": rect.y,
                        "unit": "PT",
                    },
                },
            }
        }
    )

    # Column widths
    for ci, cw in enumerate(elem.col_widths):
        reqs.append(
            {
                "updateTableColumnProperties": {
                    "objectId": oid,
                    "columnIndices": [ci],
                    "tableColumnProperties": {
                        "columnWidth": {"magnitude": max(12.0, _r(cw * sx)), "unit": "PT"}
                    },
                    "fields": "columnWidth",
                }
            }
        )

    # Horizontal-only borders (hide vertical borders cleanly)
    for pos in ("LEFT", "RIGHT", "INNER_VERTICAL"):
        reqs.append(
            {
                "updateTableBorderProperties": {
                    "objectId": oid,
                    "borderPosition": pos,
                    "tableBorderProperties": {"tableBorderFill": {"solidFill": {"color": {"rgbColor": hex_to_rgb_float("#FFFFFF")}, "alpha": 0.0}}},
                    "fields": "tableBorderFill.solidFill",
                }
            }
        )
    reqs.append(
        {
            "updateTableBorderProperties": {
                "objectId": oid,
                "borderPosition": "INNER_HORIZONTAL",
                "tableBorderProperties": {
                    "tableBorderFill": {"solidFill": {"color": {"rgbColor": hex_to_rgb_float(elem.border_color)}, "alpha": 1.0}},
                    "weight": {"magnitude": max(0.35, _r(0.5 * fs)), "unit": "PT"},
                    "dashStyle": "SOLID",
                },
                "fields": "tableBorderFill.solidFill.color,weight,dashStyle",
            }
        }
    )
    reqs.append(
        {
            "updateTableBorderProperties": {
                "objectId": oid,
                "borderPosition": "BOTTOM",
                "tableBorderProperties": {
                    "tableBorderFill": {"solidFill": {"color": {"rgbColor": hex_to_rgb_float(elem.header_border_color)}, "alpha": 1.0}},
                    "weight": {"magnitude": max(0.5, _r(1.0 * fs)), "unit": "PT"},
                    "dashStyle": "SOLID",
                },
                "fields": "tableBorderFill.solidFill.color,weight,dashStyle",
            }
        }
    )

    # Cell fills & text
    for ri, row in enumerate(elem.rows):
        for ci, cell in enumerate(row):
            loc = {"rowIndex": ri, "columnIndex": ci}
            if cell.fill:
                reqs.append(
                    {
                        "updateTableCellProperties": {
                            "objectId": oid,
                            "tableRange": {"location": loc, "rowSpan": 1, "columnSpan": 1},
                            "tableCellProperties": {
                                "tableCellBackgroundFill": {
                                    "solidFill": {"color": {"rgbColor": hex_to_rgb_float(cell.fill)}, "alpha": 1.0}
                                },
                                "contentAlignment": _GSLIDES_VALIGN.get(cell.valign, "MIDDLE"),
                            },
                            "fields": "tableCellBackgroundFill.solidFill.color,contentAlignment",
                        }
                    }
                )
            if cell.harvey is None and cell.pill is None and cell.text:
                reqs.append(
                    {
                        "insertText": {
                            "objectId": oid,
                            "cellLocation": loc,
                            "insertionIndex": 0,
                            "text": cell.text,
                        }
                    }
                )
                reqs.append(
                    {
                        "updateTextStyle": {
                            "objectId": oid,
                            "cellLocation": loc,
                            "textRange": {"type": "ALL"},
                            "style": {
                                "fontFamily": cell.font_family,
                                "fontSize": {"magnitude": max(5.5, _r(cell.font_size * fs)), "unit": "PT"},
                                "bold": bool(cell.bold),
                                "italic": bool(cell.italic),
                                "foregroundColor": {"opaqueColor": {"rgbColor": hex_to_rgb_float(cell.text_color)}},
                            },
                            "fields": "fontFamily,fontSize,bold,italic,foregroundColor",
                        }
                    }
                )
                reqs.append(
                    {
                        "updateParagraphStyle": {
                            "objectId": oid,
                            "cellLocation": loc,
                            "textRange": {"type": "ALL"},
                            "style": {"alignment": _GSLIDES_ALIGN.get(cell.align, "START")},
                            "fields": "alignment",
                        }
                    }
                )
    return reqs


def _unique_id(base: str, used: set[str]) -> str:
    cand = _safe_obj_id(base)
    if cand not in used:
        used.add(cand)
        return cand
    i = 2
    while True:
        alt = _safe_obj_id(f"{cand[:42]}_{i}")
        if alt not in used:
            used.add(alt)
            return alt
        i += 1


def _rest_image_requests(
    page_id: str,
    elem: ImageIR,
    sx: float,
    sy: float,
    fs: float,
    used_ids: set[str],
    tokens: Any,
) -> list[dict[str, Any]]:
    rect = _clamp_rect(elem.rect, sx, sy)
    if elem.url and elem.url.strip().lower().startswith(("http://", "https://")):
        oid = _unique_id(f"img_{elem.id}", used_ids)
        return [
            {
                "createImage": {
                    "objectId": oid,
                    "url": elem.url.strip(),
                    "elementProperties": {
                        "pageObjectId": page_id,
                        "size": {
                            "width": {"magnitude": _r(rect.w), "unit": "PT"},
                            "height": {"magnitude": _r(rect.h), "unit": "PT"},
                        },
                        "transform": {
                            "scaleX": 1.0,
                            "scaleY": 1.0,
                            "translateX": _r(rect.x),
                            "translateY": _r(rect.y),
                            "unit": "PT",
                        },
                    },
                }
            }
        ]
    # Fallback framed placeholder for local-only images
    ph = ShapeIR(
        id=f"{elem.id}_ph",
        kind="round_rect",
        rect=elem.rect,
        fill=tokens.surface_subtle,
        stroke=elem.border_color or tokens.card_border,
        stroke_width=elem.border_width or 0.75,
        paragraphs=[
            Paragraph.simple(
                elem.alt_text or (elem.path or "Image"),
                font_family=tokens.body_font,
                font_size=9.0,
                italic=True,
                color=tokens.text_muted,
                align="center",
                space_after=0.0,
            )
        ],
        valign="middle",
    )
    return _rest_shape_requests(page_id, ph, sx, sy, fs, used_ids)


def build_gslides_rest_payload(deck: DeckIR, *, delete_default_slide: bool = False) -> dict[str, Any]:
    """Build official Google Slides REST API presentations.batchUpdate JSON payload (720x405 pt)."""
    sx, sy, fs = deck.tokens.gslides_scale()
    requests: list[dict[str, Any]] = []
    used_ids: set[str] = set()

    for slide_ir in deck.slides:
        page_id = _unique_id(f"slide_{slide_ir.index:02d}_{slide_ir.id}", used_ids)
        requests.append(
            {
                "createSlide": {
                    "objectId": page_id,
                    "insertionIndex": slide_ir.index - 1,
                    "slideLayoutReference": {"predefinedLayout": "BLANK"},
                }
            }
        )
        requests.append(
            {
                "updatePageProperties": {
                    "objectId": page_id,
                    "pageProperties": {
                        "pageBackgroundFill": {
                            "solidFill": {
                                "color": {"rgbColor": hex_to_rgb_float(slide_ir.background)},
                                "alpha": 1.0,
                            }
                        }
                    },
                    "fields": "pageBackgroundFill.solidFill.color",
                }
            }
        )

        for elem in _expand_for_gslides(slide_ir.elements):
            if isinstance(elem, ShapeIR):
                requests.extend(_rest_shape_requests(page_id, elem, sx, sy, fs, used_ids))
            elif isinstance(elem, LineIR):
                requests.extend(_rest_line_requests(page_id, elem, sx, sy, fs, used_ids))
            elif isinstance(elem, TableIR):
                requests.extend(_rest_table_requests(page_id, elem, sx, sy, fs, used_ids))
            elif isinstance(elem, ImageIR):
                requests.extend(_rest_image_requests(page_id, elem, sx, sy, fs, used_ids, deck.tokens))

    if delete_default_slide and deck.slides:
        requests.append({"deleteObject": {"objectId": "p"}})

    return {
        "title": deck.title,
        "pageSize": {
            "width": {"magnitude": 720, "unit": "PT"},
            "height": {"magnitude": 405, "unit": "PT"},
        },
        "requests": requests,
    }


def render_gslides_rest(
    deck: DeckIR,
    out_path: str | Path,
    *,
    delete_default_slide: bool = False,
) -> Path:
    """Write Google Slides REST batchUpdate JSON to disk."""
    payload = build_gslides_rest_payload(deck, delete_default_slide=delete_default_slide)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# 2. Ready-to-run gslides mutate batch CLI JSON array (720x405 pt)
# ---------------------------------------------------------------------------


def _flatten_paragraphs(paragraphs: list[Paragraph]) -> tuple[str, dict[str, Any]]:
    """Flatten paragraphs into plain text + representative style attributes for CLI commands."""
    lines: list[str] = []
    first_run = None
    first_align = "left"
    for pi, p in enumerate(paragraphs):
        if pi == 0:
            first_align = p.align
        line = "".join(r.text for r in p.runs)
        if first_run is None and p.runs:
            first_run = p.runs[0]
        lines.append(line)
    style = {
        "fontFamily": first_run.font_family if first_run else "Arial",
        "fontSize": first_run.font_size if first_run else 10.0,
        "bold": bool(first_run.bold) if first_run else False,
        "italic": bool(first_run.italic) if first_run else False,
        "color": normalize_hex(first_run.color) if first_run else "#1F2937",
        "align": first_align,
    }
    return ("\n".join(lines), style)


def build_gslides_cli_payload(deck: DeckIR) -> list[dict[str, Any]]:
    """Build a gslides mutate batch JSON command array on 720x405 pt."""
    sx, sy, fs = deck.tokens.gslides_scale()
    ops: list[dict[str, Any]] = []
    align_map = {"left": "LEFT", "center": "CENTER", "right": "RIGHT"}
    valign_map = {"top": "TOP", "middle": "MIDDLE", "bottom": "BOTTOM"}

    for slide_ir in deck.slides:
        slide_num = slide_ir.index
        if slide_num == 1:
            # Remove default title/subtitle elements i0 & i1 on initial slide "p"
            slide_ref = "p"
            ops.append({"op": "delete-element", "element": "i0"})
            ops.append({"op": "delete-element", "element": "i1"})
        else:
            slide_ref = f"SLIDE_{slide_num}"
            ops.append({"op": "add-slide", "layout": "BLANK", "id": slide_ref})

        ops.append(
            {
                "op": "set-background",
                "slide": slide_ref,
                "color": normalize_hex(slide_ir.background),
            }
        )

        for elem in _expand_for_gslides(slide_ir.elements):
            if isinstance(elem, ShapeIR):
                rect = _clamp_rect(elem.rect, sx, sy)
                text, st = _flatten_paragraphs(elem.paragraphs)
                if elem.kind != "textbox":
                    if elem.fill:
                        ops.append(
                            {
                                "op": "add-shape",
                                "slide": slide_ref,
                                "shape_type": _CLI_SHAPE_TYPE.get(elem.kind, "RECTANGLE"),
                                "x": rect.x,
                                "y": rect.y,
                                "width": rect.w,
                                "height": rect.h,
                                "background_color": normalize_hex(elem.fill),
                            }
                        )
                    if elem.stroke and elem.stroke_width > 0 and elem.kind == "rect":
                        sw = max(0.35, _r(elem.stroke_width * fs))
                        sc = normalize_hex(elem.stroke)
                        for bx, by, bw, bh in (
                            (rect.x, rect.y, rect.w, 0.0),
                            (rect.x, rect.y + rect.h, rect.w, 0.0),
                            (rect.x, rect.y, 0.0, rect.h),
                            (rect.x + rect.w, rect.y, 0.0, rect.h),
                        ):
                            ops.append(
                                {
                                    "op": "add-line",
                                    "slide": slide_ref,
                                    "line_category": "STRAIGHT",
                                    "x": _r(bx),
                                    "y": _r(by),
                                    "width": max(0.0, _r(bw)),
                                    "height": max(0.0, _r(bh)),
                                    "line_weight": sw,
                                    "color": sc,
                                    "dash_style": "SOLID",
                                }
                            )
                elif elem.fill:
                    ops.append(
                        {
                            "op": "add-shape",
                            "slide": slide_ref,
                            "shape_type": "RECTANGLE",
                            "x": rect.x,
                            "y": rect.y,
                            "width": rect.w,
                            "height": rect.h,
                            "background_color": normalize_hex(elem.fill),
                        }
                    )

                if text.strip():
                    # Check if paragraphs share uniform style; if not, split vertically per paragraph
                    p_styles = []
                    for p in elem.paragraphs:
                        ptext = "".join(r.text for r in p.runs)
                        if not ptext.strip():
                            continue
                        r0 = p.runs[0] if p.runs else None
                        p_styles.append(
                            (
                                ptext,
                                r0.font_family if r0 else st["fontFamily"],
                                max(5.5, _r((r0.font_size if r0 else st["fontSize"]) * fs)),
                                bool(r0.bold) if r0 else st["bold"],
                                bool(r0.italic) if r0 else st["italic"],
                                normalize_hex(r0.color) if r0 else st["color"],
                                align_map.get(p.align, "LEFT"),
                            )
                        )
                    unique_styles = {(ps[1], ps[2], ps[3], ps[4], ps[5], ps[6]) for ps in p_styles}
                    if len(unique_styles) <= 1 or len(p_styles) <= 1:
                        ops.append(
                            {
                                "op": "add-textbox",
                                "slide": slide_ref,
                                "text": text,
                                "x": rect.x,
                                "y": rect.y,
                                "width": rect.w,
                                "height": rect.h,
                                "font_family": st["fontFamily"],
                                "font_size": max(5.5, _r(st["fontSize"] * fs)),
                                "bold": st["bold"],
                                "italic": st["italic"],
                                "color": st["color"],
                                "alignment": align_map.get(st["align"], "LEFT" if elem.kind == "textbox" else "CENTER"),
                                "content_alignment": valign_map.get(elem.valign, "TOP" if elem.kind == "textbox" else "MIDDLE"),
                            }
                        )
                    else:
                        weights = [max(8.0, ps[2]) for ps in p_styles]
                        total_w = sum(weights) or 1.0
                        cur_y = rect.y
                        for idx_p, (ptext, ff, fsz, bld, itl, col, aln) in enumerate(p_styles):
                            ph = _r(rect.h * (weights[idx_p] / total_w))
                            if idx_p == len(p_styles) - 1:
                                ph = max(8.0, _r(rect.y + rect.h - cur_y))
                            ops.append(
                                {
                                    "op": "add-textbox",
                                    "slide": slide_ref,
                                    "text": ptext,
                                    "x": rect.x,
                                    "y": _r(cur_y),
                                    "width": rect.w,
                                    "height": max(8.0, ph),
                                    "font_family": ff,
                                    "font_size": fsz,
                                    "bold": bld,
                                    "italic": itl,
                                    "color": col,
                                    "alignment": aln,
                                    "content_alignment": valign_map.get(elem.valign, "MIDDLE"),
                                }
                            )
                            cur_y += ph
            elif isinstance(elem, LineIR):
                x1, y1 = _clamp_pt(elem.x1, elem.y1, sx, sy)
                x2, y2 = _clamp_pt(elem.x2, elem.y2, sx, sy)
                lcmd: dict[str, Any] = {
                    "op": "add-line",
                    "slide": slide_ref,
                    "line_category": "STRAIGHT",
                    "x": _r(min(x1, x2)),
                    "y": _r(min(y1, y2)),
                    "width": max(0.0, _r(abs(x2 - x1))),
                    "height": max(0.0, _r(abs(y2 - y1))),
                    "color": normalize_hex(elem.color),
                    "line_weight": max(0.4, _r(elem.width * fs)),
                    "dash_style": _GSLIDES_DASH.get(elem.dash, "SOLID"),
                }
                if elem.end_arrow:
                    lcmd["end_arrow"] = "FILL_ARROW"
                if elem.start_arrow:
                    lcmd["start_arrow"] = "FILL_ARROW"
                ops.append(lcmd)
            elif isinstance(elem, TableIR):
                rect = _clamp_rect(elem.rect, sx, sy)
                n_rows = len(elem.rows)
                n_cols = len(elem.col_widths)
                if n_rows == 0 or n_cols == 0:
                    continue
                tid = _safe_obj_id(f"tbl_{slide_num}_{elem.id}")
                ops.append(
                    {
                        "op": "add-table",
                        "slide": slide_ref,
                        "id": tid,
                        "rows": n_rows,
                        "cols": n_cols,
                        "x": rect.x,
                        "y": rect.y,
                        "width": rect.w,
                        "height": rect.h,
                    }
                )
                for ri, row in enumerate(elem.rows):
                    for ci, cell in enumerate(row):
                        cell_text = "" if (cell.harvey is not None or cell.pill is not None) else cell.text
                        if not cell_text and not cell.fill:
                            continue
                        tcmd: dict[str, Any] = {
                            "op": "set-table-cell",
                            "table": tid,
                            "row": ri,
                            "col": ci,
                        }
                        if cell_text:
                            tcmd["text"] = cell_text
                            tcmd["font_family"] = cell.font_family
                            tcmd["font_size"] = max(5.5, _r(cell.font_size * fs))
                            tcmd["bold"] = cell.bold
                            tcmd["color"] = normalize_hex(cell.text_color)
                        if cell.fill:
                            tcmd["background_color"] = normalize_hex(cell.fill)
                        ops.append(tcmd)
            elif isinstance(elem, ImageIR):
                rect = _clamp_rect(elem.rect, sx, sy)
                if elem.url and elem.url.strip().lower().startswith(("http://", "https://")):
                    ops.append(
                        {
                            "op": "add-image",
                            "slide": slide_ref,
                            "url": elem.url.strip(),
                            "x": rect.x,
                            "y": rect.y,
                            "width": rect.w,
                            "height": rect.h,
                        }
                    )
                else:
                    ops.append(
                        {
                            "op": "add-shape",
                            "slide": slide_ref,
                            "shape_type": "ROUND_RECTANGLE",
                            "x": rect.x,
                            "y": rect.y,
                            "width": rect.w,
                            "height": rect.h,
                            "background_color": normalize_hex(deck.tokens.surface_subtle),
                        }
                    )
                    lbl = elem.alt_text or (elem.path or "Image")
                    ops.append(
                        {
                            "op": "add-textbox",
                            "slide": slide_ref,
                            "text": lbl,
                            "x": rect.x,
                            "y": rect.y,
                            "width": rect.w,
                            "height": rect.h,
                            "font_family": deck.tokens.body_font,
                            "font_size": max(5.5, _r(9.0 * fs)),
                            "italic": True,
                            "color": normalize_hex(deck.tokens.text_muted),
                            "alignment": "CENTER",
                            "content_alignment": "MIDDLE",
                        }
                    )

        if slide_ir.notes:
            ops.append({"op": "set-notes", "slide": slide_ref, "text": slide_ir.notes})

    return ops


def render_gslides_cli(deck: DeckIR, out_path: str | Path) -> Path:
    """Write gslides mutate batch CLI JSON array to disk."""
    payload = build_gslides_cli_payload(deck)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return out
