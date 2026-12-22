"""All 14 corporate slide archetype compilers and deck orchestration into DeckIR."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .charts import build_chart_elements
from .data_loader import hydrate_chart_data_ref, hydrate_table_data_ref
from .diagrams import (
    build_business_model_canvas,
    build_fishbone,
    build_funnel,
    build_gantt_roadmap,
    build_hub_and_spoke,
    build_issue_tree,
    build_layered_stack,
    build_matrix_2x2,
    build_matrix_3x3,
    build_porters_five_forces,
    build_process_chevrons,
    build_swot_tows,
    build_tam_sam_som,
    build_transformation_shift,
)
from .ir import (
    DeckIR,
    Grid12,
    LineIR,
    Paragraph,
    Rect,
    ShapeIR,
    SlideIR,
    TextRun,
    estimate_text_width_pt,
    fit_font_size,
)
from .pitch_archetypes import (
    _make_image_ir,
    build_closing_cta,
    build_logo_traction_wall,
    build_pricing_tiers,
    build_product_showcase,
    build_quote_pullout,
    build_team_grid,
)
from .tables import build_table_elements
from .tokens import DesignTokens, blend_hex

SUPPORTED_ARCHETYPES = (
    "cover_dark",
    "cover_light",
    "section_divider",
    "executive_summary",
    "multi_column",
    "kpi_metric_callouts",
    "chart_exhibit",
    "diagram_process_chevrons",
    "diagram_issue_tree",
    "diagram_matrix_2x2",
    "diagram_layered_stack",
    "diagram_transformation_shift",
    "diagram_gantt_roadmap",
    "diagram_porters_five_forces",
    "diagram_matrix_3x3",
    "diagram_tam_sam_som",
    "diagram_funnel",
    "diagram_swot_tows",
    "diagram_business_model_canvas",
    "diagram_fishbone",
    "diagram_hub_and_spoke",
    "comparison_table",
    "quote_pullout",
    "pricing_tiers",
    "team_grid",
    "logo_traction_wall",
    "product_showcase",
    "closing_cta",
)


def _get_content(slide_spec: dict[str, Any]) -> dict[str, Any]:
    """Return content dict, allowing fields at either slide.content or top-level slide."""
    c = slide_spec.get("content")
    if isinstance(c, dict):
        merged = dict(slide_spec)
        merged.update(c)
        return merged
    return dict(slide_spec)


def _resolve_deck_sections(raw_slides: list[dict[str, Any]], meta: dict[str, Any]) -> list[str]:
    """Return ordered section labels from meta.sections or inferred from section_divider slides."""
    explicit = meta.get("sections")
    if isinstance(explicit, list) and explicit:
        return [str(s).strip() for s in explicit if str(s).strip()]
    inferred: list[str] = []
    for sspec in raw_slides:
        if str(sspec.get("archetype", "")).strip().lower() == "section_divider":
            c = _get_content(sspec)
            title = str(c.get("section_title") or c.get("title") or sspec.get("action_title") or "").strip()
            if title and title not in inferred:
                inferred.append(title)
    return inferred


def _match_section_index(
    slide_spec: dict[str, Any],
    sections: list[str],
    current_idx: int,
) -> int:
    """Resolve 0-based active section index for a slide."""
    if not sections:
        return -1
    raw = slide_spec.get("section")
    if isinstance(raw, int):
        return max(0, min(len(sections) - 1, raw))
    if isinstance(raw, str) and raw.strip():
        needle = raw.strip().lower()
        for i, sec in enumerate(sections):
            if sec.lower() == needle or needle in sec.lower() or sec.lower() in needle:
                return i
    kicker = str(slide_spec.get("kicker") or "").strip().lower()
    if kicker:
        for i, sec in enumerate(sections):
            if sec.lower() in kicker:
                return i
    return max(0, min(len(sections) - 1, current_idx))


def _add_progress_bar(
    slide: SlideIR,
    grid: Grid12,
    tokens: DesignTokens,
    sections: list[str],
    active_idx: int,
) -> None:
    """Render a slim consulting section progress bar along the bottom edge (y=518..536pt)."""
    if not sections:
        return
    sid = slide.id
    n = len(sections)
    gap = 4.0
    seg_w = (grid.usable_w - gap * (n - 1)) / n
    bar_y = 518.0
    bar_h = 2.5
    lbl_y = 521.5
    lbl_h = 13.5

    for i, label in enumerate(sections):
        sx = grid.margin_left + i * (seg_w + gap)
        is_active = i == active_idx
        is_done = active_idx >= 0 and i < active_idx
        if is_active:
            bar_color = tokens.accent_blue
            txt_color = tokens.accent_blue
        elif is_done:
            bar_color = blend_hex(tokens.accent_blue, "#FFFFFF", 0.55)
            txt_color = tokens.text_secondary
        else:
            bar_color = tokens.surface_muted
            txt_color = tokens.text_muted

        slide.add(
            ShapeIR(
                id=f"{sid}_prog_bar_{i}",
                kind="rect",
                rect=Rect(sx, bar_y, seg_w, bar_h),
                fill=bar_color,
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )
        short_label = label if len(label) <= 22 else f"{label[:20]}.."
        slide.add(
            ShapeIR(
                id=f"{sid}_prog_lbl_{i}",
                kind="textbox",
                rect=Rect(sx, lbl_y, seg_w, lbl_h),
                paragraphs=[
                    Paragraph.simple(
                        short_label,
                        font_family=tokens.body_font,
                        font_size=7.0,
                        bold=is_active,
                        color=txt_color,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 1.0, 0.0, 1.0),
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )


def _add_key_takeaway_strip(
    slide: SlideIR,
    grid: Grid12,
    tokens: DesignTokens,
    raw_takeaway: Any,
    bottom_limit: float,
) -> float:
    """Render a compact left-accented KEY TAKEAWAY strip above the footer and return new content bottom."""
    label = "KEY TAKEAWAY"
    if isinstance(raw_takeaway, dict):
        label = str(raw_takeaway.get("label") or "KEY TAKEAWAY").upper()
        body = str(raw_takeaway.get("text") or raw_takeaway.get("body") or "").strip()
    elif isinstance(raw_takeaway, list):
        items = [str(x).strip() for x in raw_takeaway if str(x).strip()]
        if len(items) > 1:
            label = "KEY TAKEAWAYS"
        body = "  |  ".join(items)
    else:
        body = str(raw_takeaway or "").strip()

    if not body:
        return bottom_limit

    sid = slide.id
    strip_h = 34.0 if len(body) <= 125 else 42.0
    strip_y = bottom_limit - strip_h - 3.0
    slide.add(
        ShapeIR(
            id=f"{sid}_kt_bg",
            kind="rect",
            rect=Rect(grid.margin_left, strip_y, grid.usable_w, strip_h),
            fill=tokens.surface_tint,
            stroke=tokens.card_border,
            stroke_width=0.5,
            role="card",
            z_index=22,
            allow_overlap=True,
        )
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_kt_bar",
            kind="rect",
            rect=Rect(grid.margin_left, strip_y, 3.5, strip_h),
            fill=tokens.accent_blue,
            role="accent",
            z_index=24,
            allow_overlap=True,
        )
    )
    label_w = 104.0
    slide.add(
        ShapeIR(
            id=f"{sid}_kt_lbl",
            kind="textbox",
            rect=Rect(grid.margin_left + 10.0, strip_y + 2.0, label_w, strip_h - 4.0),
            paragraphs=[
                Paragraph.simple(
                    label,
                    font_family=tokens.body_font,
                    font_size=7.8,
                    bold=True,
                    color=tokens.accent_blue,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(0.0, 2.0, 0.0, 0.0),
            role="text",
            z_index=25,
            allow_overlap=False,
        )
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_kt_txt",
            kind="textbox",
            rect=Rect(
                grid.margin_left + 10.0 + label_w + 4.0,
                strip_y + 2.0,
                grid.usable_w - label_w - 22.0,
                strip_h - 4.0,
            ),
            paragraphs=[
                Paragraph.simple(
                    body,
                    font_family=tokens.body_font,
                    font_size=8.8,
                    bold=True,
                    color=tokens.text_primary,
                    align="left",
                    space_after=0.0,
                    line_spacing=1.15,
                )
            ],
            valign="middle",
            padding=(0.0, 2.0, 0.0, 2.0),
            role="text",
            z_index=25,
            allow_overlap=False,
        )
    )
    return strip_y - 6.0


def _add_standard_chrome(
    slide: SlideIR,
    slide_spec: dict[str, Any],
    meta: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
    sections: list[str] | None = None,
    active_section_idx: int = -1,
) -> Rect:
    """Add kicker, auto-fitted 1-2 line action_title, 0.75pt divider, optional subtitle, source, and slide number."""
    sid = slide.id
    kicker = str(slide_spec.get("kicker") or "").strip()
    title = str(slide_spec.get("action_title") or slide_spec.get("title") or "").strip()
    subtitle = str(slide_spec.get("subtitle") or "").strip()

    if kicker:
        slide.add(
            ShapeIR(
                id=f"{sid}_kicker",
                kind="textbox",
                rect=Rect(grid.margin_left, 13.0, grid.usable_w, 13.0),
                paragraphs=[
                    Paragraph.simple(
                        kicker.upper(),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.accent_blue,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="bottom",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )
        title_y = 27.0
        title_h = 52.0
    else:
        title_y = 18.0
        title_h = 60.0

    title_size = fit_font_size(
        title,
        grid.usable_w,
        title_h,
        font_family=tokens.display_font,
        bold=True,
        max_pt=20.5,
        min_pt=13.5,
        max_lines=2,
        line_spacing=1.14,
        pad_x=2.0,
        pad_y=2.0,
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_title",
            kind="textbox",
            rect=Rect(grid.margin_left, title_y, grid.usable_w, title_h),
            paragraphs=[
                Paragraph.simple(
                    title,
                    font_family=tokens.display_font,
                    font_size=title_size,
                    bold=True,
                    color=tokens.text_primary,
                    align="left",
                    space_after=0.0,
                    line_spacing=1.14,
                )
            ],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="chrome",
            z_index=25,
            allow_overlap=False,
        )
    )

    # Crisp 0.75pt header divider rule
    slide.add(
        LineIR(
            id=f"{sid}_hdiv",
            x1=grid.margin_left,
            y1=grid.divider_y,
            x2=grid.w - grid.margin_right,
            y2=grid.divider_y,
            color=tokens.rule_header,
            width=tokens.header_divider_pt,
            role="chrome",
            z_index=24,
        )
    )

    has_sub = bool(subtitle)
    if has_sub:
        slide.add(
            ShapeIR(
                id=f"{sid}_sub",
                kind="textbox",
                rect=Rect(grid.margin_left, grid.subtitle_y, grid.usable_w, 18.0),
                paragraphs=[
                    Paragraph.simple(
                        subtitle,
                        font_family=tokens.body_font,
                        font_size=10.0,
                        italic=False,
                        color=tokens.text_secondary,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=24,
                allow_overlap=False,
            )
        )

    # Optional bottom-left Source line + optional footnote + bottom-right slide number
    lang = str(slide_spec.get("language") or meta.get("language") or "en").strip().lower()
    source_prefix = "Sumber: " if lang == "id" else "Source: "
    raw_source = str(slide_spec.get("source") or meta.get("default_source") or "").strip()
    if raw_source and not raw_source.lower().startswith(("source", "sumber")):
        raw_source = f"{source_prefix}{raw_source}"
    footnote = str(slide_spec.get("footnote") or "").strip()
    if footnote and raw_source:
        footer_text = f"{footnote}  |  {raw_source}"
    else:
        footer_text = footnote or raw_source

    show_progress = bool(sections) and not slide_spec.get("hide_progress_bar", False)
    footer_y = 497.0 if show_progress else grid.footer_y
    footer_h = 16.0 if show_progress else grid.footer_h
    content_bottom = 490.0 if show_progress else grid.content_bottom

    slide.add(
        LineIR(
            id=f"{sid}_fdiv",
            x1=grid.margin_left,
            y1=footer_y - 3.0,
            x2=grid.w - grid.margin_right,
            y2=footer_y - 3.0,
            color=tokens.rule_subtle,
            width=0.5,
            role="chrome",
            z_index=24,
        )
    )
    if footer_text:
        slide.add(
            ShapeIR(
                id=f"{sid}_source",
                kind="textbox",
                rect=Rect(grid.margin_left, footer_y, grid.usable_w - 64.0, footer_h),
                paragraphs=[
                    Paragraph.simple(
                        footer_text,
                        font_family=tokens.body_font,
                        font_size=7.6 if show_progress else 7.8,
                        color=tokens.text_muted,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )
    if not slide_spec.get("hide_slide_number", False):
        snum = str(slide_spec.get("slide_number", slide.index))
        slide.add(
            ShapeIR(
                id=f"{sid}_snum",
                kind="textbox",
                rect=Rect(grid.w - grid.margin_right - 48.0, footer_y, 48.0, footer_h),
                paragraphs=[
                    Paragraph.simple(
                        snum,
                        font_family=tokens.body_font,
                        font_size=8.2 if show_progress else 8.5,
                        bold=True,
                        color=tokens.text_secondary,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )

    if show_progress and sections:
        _add_progress_bar(slide, grid, tokens, sections, active_section_idx)

    content = _get_content(slide_spec)
    raw_takeaway = (
        slide_spec.get("key_takeaway")
        or slide_spec.get("key_takeaways")
        or content.get("key_takeaway")
        or content.get("key_takeaways")
    )
    if raw_takeaway:
        content_bottom = _add_key_takeaway_strip(slide, grid, tokens, raw_takeaway, content_bottom)

    base_rect = grid.content_rect(has_subtitle=has_sub)
    return Rect(base_rect.x, base_rect.y, base_rect.w, max(120.0, content_bottom - base_rect.y))


# ---------------------------------------------------------------------------
# 1 & 2. Cover Dark / Cover Light
# ---------------------------------------------------------------------------


def _build_cover(
    slide: SlideIR,
    slide_spec: dict[str, Any],
    meta: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
    *,
    dark: bool,
) -> None:
    sid = slide.id
    c = _get_content(slide_spec)
    slide.background = tokens.bg_dark if dark else tokens.bg_light

    title = str(c.get("title") or slide_spec.get("action_title") or meta.get("title") or "Executive Presentation")
    subtitle = str(c.get("subtitle") or meta.get("subtitle") or "")
    kicker = str(c.get("kicker") or meta.get("client") or "").strip()

    # Left structural accent rule / geometric vertical bar
    if dark:
        slide.add(
            ShapeIR(
                id=f"{sid}_accent_v",
                kind="rect",
                rect=Rect(0.0, 0.0, 12.0, grid.h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=15,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_accent_h",
                kind="rect",
                rect=Rect(grid.margin_left + 12.0, 128.0, 72.0, 4.0),
                fill=tokens.accent_blue,
                role="accent",
                z_index=15,
                allow_overlap=False,
            )
        )
    else:
        slide.add(
            ShapeIR(
                id=f"{sid}_accent_navy",
                kind="rect",
                rect=Rect(0.0, 0.0, 14.0, grid.h),
                fill=tokens.accent_navy,
                role="accent",
                z_index=15,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_accent_blue",
                kind="rect",
                rect=Rect(14.0, 0.0, 4.0, grid.h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=15,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_accent_h",
                kind="rect",
                rect=Rect(grid.margin_left + 12.0, 128.0, 72.0, 3.5),
                fill=tokens.accent_blue,
                role="accent",
                z_index=15,
                allow_overlap=False,
            )
        )

    left_x = grid.margin_left + 12.0
    text_w = grid.usable_w - 64.0

    if kicker:
        slide.add(
            ShapeIR(
                id=f"{sid}_kicker",
                kind="textbox",
                rect=Rect(left_x, 96.0, text_w, 22.0),
                paragraphs=[
                    Paragraph.simple(
                        kicker.upper(),
                        font_family=tokens.body_font,
                        font_size=10.0,
                        bold=True,
                        color=tokens.accent_cyan if dark else tokens.accent_blue,
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

    tsize = fit_font_size(
        title,
        text_w,
        150.0,
        font_family=tokens.display_font,
        bold=True,
        max_pt=38.0,
        min_pt=24.0,
        max_lines=3,
        line_spacing=1.15,
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_title",
            kind="textbox",
            rect=Rect(left_x, 148.0, text_w, 152.0),
            paragraphs=[
                Paragraph.simple(
                    title,
                    font_family=tokens.display_font,
                    font_size=tsize,
                    bold=True,
                    color=tokens.text_inverse if dark else tokens.text_primary,
                    align="left",
                    space_after=0.0,
                    line_spacing=1.15,
                )
            ],
            valign="top",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=20,
            allow_overlap=False,
        )
    )

    if subtitle:
        slide.add(
            ShapeIR(
                id=f"{sid}_subtitle",
                kind="textbox",
                rect=Rect(left_x, 312.0, text_w * 0.88, 68.0),
                paragraphs=[
                    Paragraph.simple(
                        subtitle,
                        font_family=tokens.body_font,
                        font_size=15.0,
                        color=tokens.text_inverse_muted if dark else tokens.text_secondary,
                        align="left",
                        space_after=0.0,
                        line_spacing=1.25,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

    # Bottom metadata bar
    slide.add(
        LineIR(
            id=f"{sid}_meta_rule",
            x1=left_x,
            y1=458.0,
            x2=grid.w - grid.margin_right,
            y2=458.0,
            color=blend_hex(tokens.bg_dark, "#FFFFFF", 0.22) if dark else tokens.rule_subtle,
            width=0.75,
            role="chrome",
            z_index=18,
        )
    )

    raw_meta = c.get("metadata")
    meta_parts: list[str] = []
    if isinstance(raw_meta, list):
        meta_parts = [str(x) for x in raw_meta if x]
    elif isinstance(raw_meta, dict):
        for k in ("client", "author", "date", "tag", "confidentiality"):
            if raw_meta.get(k):
                meta_parts.append(str(raw_meta[k]))
    else:
        for k in ("author", "date", "confidentiality"):
            if meta.get(k):
                meta_parts.append(str(meta[k]))
    if not meta_parts:
        meta_parts = ["Strategy & Transformation Practice", "CONFIDENTIAL"]

    slide.add(
        ShapeIR(
            id=f"{sid}_meta_left",
            kind="textbox",
            rect=Rect(left_x, 470.0, grid.usable_w - 160.0, 32.0),
            paragraphs=[
                Paragraph.simple(
                    "   |   ".join(meta_parts[:-1] if len(meta_parts) > 2 else meta_parts),
                    font_family=tokens.body_font,
                    font_size=9.5,
                    color=tokens.text_inverse_muted if dark else tokens.text_secondary,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="chrome",
            z_index=20,
            allow_overlap=False,
        )
    )
    if len(meta_parts) > 2:
        slide.add(
            ShapeIR(
                id=f"{sid}_meta_right",
                kind="textbox",
                rect=Rect(grid.w - grid.margin_right - 140.0, 470.0, 140.0, 32.0),
                paragraphs=[
                    Paragraph.simple(
                        meta_parts[-1].upper(),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.accent_cyan if dark else tokens.text_muted,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=20,
                allow_overlap=False,
            )
        )


# ---------------------------------------------------------------------------
# 3. Section Divider (split navy/white canvas + agenda highlighting active)
# ---------------------------------------------------------------------------


def _build_section_divider(
    slide: SlideIR,
    slide_spec: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
) -> None:
    sid = slide.id
    c = _get_content(slide_spec)
    slide.background = tokens.bg_light

    left_panel_w = grid.w * 0.42
    slide.add(
        ShapeIR(
            id=f"{sid}_left_bg",
            kind="rect",
            rect=Rect(0.0, 0.0, left_panel_w, grid.h),
            fill=tokens.bg_dark,
            role="background",
            z_index=5,
            allow_overlap=True,
        )
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_accent_strip",
            kind="rect",
            rect=Rect(left_panel_w, 0.0, 4.0, grid.h),
            fill=tokens.accent_blue,
            role="accent",
            z_index=12,
            allow_overlap=False,
        )
    )

    sec_num = str(c.get("section_number", "01"))
    sec_title = str(c.get("section_title") or slide_spec.get("action_title") or "Section Overview")
    sec_sub = str(c.get("section_subtitle") or slide_spec.get("subtitle") or "")

    slide.add(
        ShapeIR(
            id=f"{sid}_sec_num",
            kind="textbox",
            rect=Rect(grid.margin_left, 118.0, left_panel_w - grid.margin_left - 24.0, 76.0),
            paragraphs=[
                Paragraph.simple(
                    sec_num,
                    font_family=tokens.display_font,
                    font_size=56.0,
                    bold=True,
                    color=tokens.accent_cyan,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="bottom",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=20,
            allow_overlap=False,
        )
    )
    tsize = fit_font_size(
        sec_title,
        left_panel_w - grid.margin_left - 24.0,
        120.0,
        font_family=tokens.display_font,
        bold=True,
        max_pt=28.0,
        min_pt=18.0,
        max_lines=3,
    )
    slide.add(
        ShapeIR(
            id=f"{sid}_sec_title",
            kind="textbox",
            rect=Rect(grid.margin_left, 206.0, left_panel_w - grid.margin_left - 24.0, 120.0),
            paragraphs=[
                Paragraph.simple(
                    sec_title,
                    font_family=tokens.display_font,
                    font_size=tsize,
                    bold=True,
                    color=tokens.text_inverse,
                    align="left",
                    space_after=0.0,
                    line_spacing=1.18,
                )
            ],
            valign="top",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=20,
            allow_overlap=False,
        )
    )
    if sec_sub:
        slide.add(
            ShapeIR(
                id=f"{sid}_sec_sub",
                kind="textbox",
                rect=Rect(grid.margin_left, 338.0, left_panel_w - grid.margin_left - 24.0, 96.0),
                paragraphs=[
                    Paragraph.simple(
                        sec_sub,
                        font_family=tokens.body_font,
                        font_size=11.0,
                        color=tokens.text_inverse_muted,
                        align="left",
                        space_after=0.0,
                        line_spacing=1.3,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

    # Right agenda list
    right_x = left_panel_w + 42.0
    right_w = grid.w - right_x - grid.margin_right
    slide.add(
        ShapeIR(
            id=f"{sid}_ag_hdr",
            kind="textbox",
            rect=Rect(right_x, 96.0, right_w, 22.0),
            paragraphs=[
                Paragraph.simple(
                    "AGENDA",
                    font_family=tokens.body_font,
                    font_size=9.5,
                    bold=True,
                    color=tokens.text_muted,
                    align="left",
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(0.0, 0.0, 0.0, 0.0),
            role="text",
            z_index=20,
            allow_overlap=False,
        )
    )
    slide.add(
        LineIR(
            id=f"{sid}_ag_rule",
            x1=right_x,
            y1=122.0,
            x2=right_x + right_w,
            y2=122.0,
            color=tokens.rule_subtle,
            width=0.75,
            role="chrome",
            z_index=18,
        )
    )

    raw_agenda = c.get("agenda", [])
    active_idx = c.get("active_index")
    agenda_items: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_agenda):
        if isinstance(item, dict):
            agenda_items.append(
                {
                    "number": str(item.get("number", f"0{idx + 1}")),
                    "title": str(item.get("title", "")),
                    "active": bool(item.get("active", idx == active_idx)),
                }
            )
        else:
            agenda_items.append(
                {
                    "number": f"0{idx + 1}",
                    "title": str(item),
                    "active": idx == active_idx,
                }
            )

    if agenda_items:
        row_h = min(56.0, 320.0 / len(agenda_items))
        start_y = 142.0
        for idx, item in enumerate(agenda_items):
            ry = start_y + idx * row_h
            is_act = item["active"]
            if is_act:
                slide.add(
                    ShapeIR(
                        id=f"{sid}_ag_hl_{idx}",
                        kind="rect",
                        rect=Rect(right_x, ry + 2.0, right_w, row_h - 6.0),
                        fill=tokens.surface_tint,
                        role="container",
                        z_index=12,
                        allow_overlap=False,
                    )
                )
                slide.add(
                    ShapeIR(
                        id=f"{sid}_ag_bar_{idx}",
                        kind="rect",
                        rect=Rect(right_x, ry + 2.0, 3.5, row_h - 6.0),
                        fill=tokens.accent_blue,
                        role="accent",
                        z_index=16,
                        allow_overlap=True,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_ag_tx_{idx}",
                    kind="textbox",
                    rect=Rect(right_x + 14.0, ry + 2.0, right_w - 20.0, row_h - 6.0),
                    paragraphs=[
                        Paragraph(
                            runs=[
                                TextRun(
                                    text=f"{item['number']}   ",
                                    font_family=tokens.body_font,
                                    font_size=12.0,
                                    bold=True,
                                    color=tokens.accent_blue if is_act else tokens.text_muted,
                                ),
                                TextRun(
                                    text=item["title"],
                                    font_family=tokens.body_font,
                                    font_size=12.5 if is_act else 11.5,
                                    bold=is_act,
                                    color=tokens.text_primary if is_act else tokens.text_muted,
                                ),
                            ],
                            align="left",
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

    if not slide_spec.get("hide_slide_number", False):
        slide.add(
            ShapeIR(
                id=f"{sid}_snum",
                kind="textbox",
                rect=Rect(grid.w - grid.margin_right - 48.0, grid.footer_y, 48.0, grid.footer_h),
                paragraphs=[
                    Paragraph.simple(
                        str(slide_spec.get("slide_number", slide.index)),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.text_secondary,
                        align="right",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="chrome",
                z_index=25,
                allow_overlap=False,
            )
        )


# ---------------------------------------------------------------------------
# 4. Executive Summary (governing-thought banner + 3-4 numbered synthesis rows)
# ---------------------------------------------------------------------------


def _build_executive_summary(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    sid = slide.id
    gov_label = str(content.get("governing_label", "GOVERNING THOUGHT")).upper()
    gov_text = str(content.get("governing_thought", ""))
    pillars: list[dict[str, Any]] = content.get("pillars", [])

    banner_h = 64.0 if gov_text else 0.0
    if gov_text:
        brect = Rect(area.x, area.y, area.w, banner_h)
        slide.add(
            ShapeIR(
                id=f"{sid}_gov_bg",
                kind="rect",
                rect=brect,
                fill=tokens.surface_tint,
                stroke=tokens.card_border,
                stroke_width=0.75,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_gov_bar",
                kind="rect",
                rect=Rect(brect.x, brect.y, 4.5, brect.h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_gov_txt",
                kind="textbox",
                rect=brect.inset(14.0, 6.0, 12.0, 6.0),
                paragraphs=[
                    Paragraph.simple(
                        gov_label,
                        font_family=tokens.body_font,
                        font_size=8.0,
                        bold=True,
                        color=tokens.accent_blue,
                        space_after=3.0,
                    ),
                    Paragraph.simple(
                        gov_text,
                        font_family=tokens.body_font,
                        font_size=11.0,
                        bold=True,
                        color=tokens.text_primary,
                        space_after=0.0,
                        line_spacing=1.2,
                    ),
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )

    if not pillars:
        return

    rows_top = area.y + banner_h + (14.0 if banner_h else 0.0)
    rows_h = area.bottom - rows_top
    n = len(pillars)
    row_h = rows_h / n

    num_w = 34.0
    title_w = min(228.0, area.w * 0.27)
    has_any_metric = any(bool(p.get("metric")) for p in pillars)
    metric_w = 112.0 if has_any_metric else 0.0
    bullets_x = area.x + num_w + 12.0 + title_w + 14.0
    bullets_w = area.right - bullets_x - (metric_w + 12.0 if has_any_metric else 0.0)

    for idx, pil in enumerate(pillars):
        ry = rows_top + idx * row_h
        if idx > 0:
            slide.add(
                LineIR(
                    id=f"{sid}_es_div_{idx}",
                    x1=area.x,
                    y1=ry,
                    x2=area.right,
                    y2=ry,
                    color=tokens.rule_subtle,
                    width=0.6,
                    role="connector",
                    z_index=15,
                )
            )

        num = str(pil.get("number", f"0{idx + 1}"))
        badge_h = 28.0
        slide.add(
            ShapeIR(
                id=f"{sid}_es_num_{idx}",
                kind="rect",
                rect=Rect(area.x, ry + (row_h - badge_h) / 2.0, num_w, badge_h),
                fill=tokens.accent_navy if idx == 0 else tokens.accent_blue,
                paragraphs=[
                    Paragraph.simple(
                        num,
                        font_family=tokens.body_font,
                        font_size=11.0,
                        bold=True,
                        color=tokens.text_inverse,
                        align="center",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="badge",
                z_index=18,
                allow_overlap=False,
            )
        )

        # Pillar headline
        slide.add(
            ShapeIR(
                id=f"{sid}_es_ttl_{idx}",
                kind="textbox",
                rect=Rect(area.x + num_w + 12.0, ry + 6.0, title_w, row_h - 12.0),
                paragraphs=[
                    Paragraph.simple(
                        str(pil.get("title", "")),
                        font_family=tokens.body_font,
                        font_size=11.0,
                        bold=True,
                        color=tokens.text_primary,
                        align="left",
                        space_after=0.0,
                        line_spacing=1.18,
                    )
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

        # Evidence bullets
        bparas = [
            Paragraph.simple(
                f"•  {b}",
                font_family=tokens.body_font,
                font_size=9.5 if n <= 4 else 8.8,
                color=tokens.text_body,
                align="left",
                space_after=3.5,
                line_spacing=1.15,
            )
            for b in pil.get("bullets", [])
        ]
        if bparas:
            slide.add(
                ShapeIR(
                    id=f"{sid}_es_bul_{idx}",
                    kind="textbox",
                    rect=Rect(bullets_x, ry + 6.0, bullets_w, row_h - 12.0),
                    paragraphs=bparas,
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )

        # Optional right metric callout box
        if has_any_metric and pil.get("metric"):
            m_h = min(54.0, row_h - 14.0)
            mrect = Rect(area.right - metric_w, ry + (row_h - m_h) / 2.0, metric_w, m_h)
            mparas = [
                Paragraph.simple(
                    str(pil["metric"]),
                    font_family=tokens.display_font,
                    font_size=17.0,
                    bold=True,
                    color=tokens.accent_blue,
                    align="center",
                    space_after=1.0,
                )
            ]
            if pil.get("metric_label"):
                mparas.append(
                    Paragraph.simple(
                        str(pil["metric_label"]),
                        font_family=tokens.body_font,
                        font_size=7.5,
                        color=tokens.text_secondary,
                        align="center",
                        space_after=0.0,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_es_met_{idx}",
                    kind="rect",
                    rect=mrect,
                    fill=tokens.surface_subtle,
                    stroke=tokens.card_border,
                    stroke_width=0.6,
                    paragraphs=mparas,
                    valign="middle",
                    padding=(4.0, 2.0, 4.0, 2.0),
                    role="container",
                    z_index=18,
                    allow_overlap=False,
                )
            )


# ---------------------------------------------------------------------------
# 5. Multi-Column (2-5 columns, equal or custom 12-col spans, bullets/KPI/chart/table)
# ---------------------------------------------------------------------------


def _resolve_column_rects(
    columns: list[dict[str, Any]],
    layout: str,
    grid: Grid12,
    y: float,
    h: float,
) -> list[Rect]:
    n = len(columns)
    explicit_spans = [int(c["span"]) for c in columns if c.get("span")]
    if len(explicit_spans) == n and sum(explicit_spans) <= 12:
        return grid.split_columns(explicit_spans, y, h)

    if "+" in layout:
        try:
            parts = [int(p.strip()) for p in layout.split("+")]
            if len(parts) == n and sum(parts) <= 12:
                return grid.split_columns(parts, y, h)
        except ValueError:
            pass

    return grid.split_equal(n, y, h)


def _build_multi_column(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
) -> None:
    sid = slide.id
    columns: list[dict[str, Any]] = content.get("columns", [])
    if not columns:
        return

    bottom_banner = content.get("bottom_banner")
    banner_h = 36.0 if isinstance(bottom_banner, dict) and bottom_banner.get("text") else 0.0
    col_h = area.h - (banner_h + 10.0 if banner_h else 0.0)
    layout = str(content.get("layout", "equal"))
    col_rects = _resolve_column_rects(columns, layout, grid, area.y, col_h)

    seq = tokens.chart_sequential
    for idx, (col, crect) in enumerate(zip(columns, col_rects, strict=False)):
        style = str(col.get("style", "card")).lower()
        accent = tokens.resolve_color(col.get("accent_color"), tokens.accent_blue if style == "highlight" else seq[idx % len(seq)])

        if style in ("card", "highlight"):
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_bg_{idx}",
                    kind="rect",
                    rect=crect,
                    fill=tokens.surface_tint if style == "highlight" else tokens.surface_subtle,
                    stroke=tokens.accent_blue if style == "highlight" else tokens.card_border,
                    stroke_width=1.0 if style == "highlight" else 0.75,
                    role="container",
                    z_index=12,
                    allow_overlap=False,
                )
            )
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_bar_{idx}",
                    kind="rect",
                    rect=Rect(crect.x, crect.y, crect.w, 3.5),
                    fill=accent,
                    role="accent",
                    z_index=16,
                    allow_overlap=True,
                )
            )
            inner = crect.inset(12.0, 12.0, 12.0, 10.0)
        else:
            # Clean column with top accent rule
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_bar_{idx}",
                    kind="rect",
                    rect=Rect(crect.x, crect.y, crect.w, 2.5),
                    fill=accent,
                    role="accent",
                    z_index=16,
                    allow_overlap=False,
                )
            )
            inner = crect.inset(2.0, 10.0, 2.0, 4.0)

        cursor_y = inner.y
        header = str(col.get("header", ""))
        sub = str(col.get("subtitle", ""))
        if header:
            hdr_h = 22.0 if len(header) < 34 else 32.0
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_hdr_{idx}",
                    kind="textbox",
                    rect=Rect(inner.x, cursor_y, inner.w, hdr_h),
                    paragraphs=[
                        Paragraph.simple(
                            header,
                            font_family=tokens.body_font,
                            font_size=11.5 if len(columns) <= 3 else 10.0,
                            bold=True,
                            color=tokens.text_primary,
                            space_after=0.0,
                            line_spacing=1.12,
                        )
                    ],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )
            cursor_y += hdr_h + 2.0
        if sub:
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_sub_{idx}",
                    kind="textbox",
                    rect=Rect(inner.x, cursor_y, inner.w, 16.0),
                    paragraphs=[
                        Paragraph.simple(
                            sub,
                            font_family=tokens.body_font,
                            font_size=8.5,
                            italic=True,
                            color=tokens.text_secondary,
                            space_after=0.0,
                        )
                    ],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )
            cursor_y += 18.0

        # Optional nested KPI hero block
        kpi = col.get("kpi")
        if isinstance(kpi, dict) and kpi.get("value"):
            kh = 56.0
            kparas = [
                Paragraph.simple(
                    str(kpi["value"]),
                    font_family=tokens.display_font,
                    font_size=28.0,
                    bold=True,
                    color=accent,
                    space_after=1.0,
                )
            ]
            if kpi.get("label"):
                kparas.append(
                    Paragraph.simple(
                        str(kpi["label"]),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=tokens.text_secondary,
                        space_after=0.0,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_kpi_{idx}",
                    kind="textbox",
                    rect=Rect(inner.x, cursor_y, inner.w, kh),
                    paragraphs=kparas,
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )
            cursor_y += kh + 6.0

        # Optional nested chart
        if isinstance(col.get("chart"), dict):
            rem_h = max(100.0, inner.bottom - cursor_y)
            slide.extend(build_chart_elements(f"{sid}_mc_ch_{idx}", Rect(inner.x, cursor_y, inner.w, rem_h), col["chart"], tokens))
            continue

        # Optional nested table
        if isinstance(col.get("table"), dict):
            rem_h = max(100.0, inner.bottom - cursor_y)
            slide.extend(build_table_elements(f"{sid}_mc_tb_{idx}", Rect(inner.x, cursor_y, inner.w, rem_h), col["table"], tokens))
            continue

        # Optional bottom callout card inside column
        callout = col.get("callout")
        callout_h = 56.0 if isinstance(callout, dict) and (callout.get("title") or callout.get("body")) else 0.0

        # Bullet list
        bullets = col.get("bullets", [])
        if bullets:
            b_avail_h = max(30.0, inner.bottom - cursor_y - (callout_h + 8.0 if callout_h else 0.0))
            bfont = 9.5 if len(columns) <= 3 else 8.5
            bparas: list[Paragraph] = []
            for b in bullets:
                if isinstance(b, dict):
                    runs = [
                        TextRun(text="•  ", font_family=tokens.body_font, font_size=bfont, bold=True, color=accent),
                    ]
                    if b.get("bold_prefix"):
                        runs.append(
                            TextRun(text=f"{b['bold_prefix']} ", font_family=tokens.body_font, font_size=bfont, bold=True, color=tokens.text_primary)
                        )
                    runs.append(
                        TextRun(text=str(b.get("text", "")), font_family=tokens.body_font, font_size=bfont, color=tokens.text_body)
                    )
                    bparas.append(Paragraph(runs=runs, space_after=5.0, line_spacing=1.18))
                else:
                    bparas.append(
                        Paragraph.simple(
                            f"•  {b}",
                            font_family=tokens.body_font,
                            font_size=bfont,
                            color=tokens.text_body,
                            space_after=5.0,
                            line_spacing=1.18,
                        )
                    )
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_bul_{idx}",
                    kind="textbox",
                    rect=Rect(inner.x, cursor_y, inner.w, b_avail_h),
                    paragraphs=bparas,
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )

        if callout_h > 0 and isinstance(callout, dict):
            cy = inner.bottom - callout_h
            cparas: list[Paragraph] = []
            if callout.get("title"):
                cparas.append(
                    Paragraph.simple(
                        str(callout["title"]),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        bold=True,
                        color=accent,
                        space_after=2.0,
                    )
                )
            if callout.get("body"):
                cparas.append(
                    Paragraph.simple(
                        str(callout["body"]),
                        font_family=tokens.body_font,
                        font_size=8.5,
                        color=tokens.text_body,
                        space_after=0.0,
                        line_spacing=1.15,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_mc_co_{idx}",
                    kind="rect",
                    rect=Rect(inner.x, cy, inner.w, callout_h),
                    fill=tokens.bg_light,
                    stroke=accent,
                    stroke_width=0.75,
                    paragraphs=cparas,
                    valign="middle",
                    padding=(8.0, 4.0, 8.0, 4.0),
                    role="badge",
                    z_index=22,
                    allow_overlap=True,
                )
            )

    if banner_h > 0 and isinstance(bottom_banner, dict):
        by = area.bottom - banner_h
        lbl = str(bottom_banner.get("label", "KEY IMPLICATION")).upper()
        txt = str(bottom_banner.get("text", ""))
        slide.add(
            ShapeIR(
                id=f"{sid}_mc_banner",
                kind="rect",
                rect=Rect(area.x, by, area.w, banner_h),
                fill=tokens.accent_navy,
                paragraphs=[
                    Paragraph(
                        runs=[
                            TextRun(text=f"{lbl}:  ", font_family=tokens.body_font, font_size=9.0, bold=True, color=tokens.accent_cyan),
                            TextRun(text=txt, font_family=tokens.body_font, font_size=9.5, color=tokens.text_inverse),
                        ],
                        align="left",
                        space_after=0.0,
                    )
                ],
                valign="middle",
                padding=(12.0, 4.0, 12.0, 4.0),
                role="container",
                z_index=18,
                allow_overlap=False,
            )
        )


# ---------------------------------------------------------------------------
# 6. KPI Metric Callouts (3-6 hero numbers 36-44pt + optional lower zone)
# ---------------------------------------------------------------------------


def _build_kpi_callouts(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
) -> None:
    sid = slide.id
    metrics: list[dict[str, Any]] = content.get("metrics", [])
    if not metrics:
        return

    lower_chart = content.get("lower_chart")
    lower_takeaway = content.get("lower_takeaway")
    has_lower_chart = isinstance(lower_chart, dict)
    has_lower_takeaway = isinstance(lower_takeaway, dict) or isinstance(lower_takeaway, str)

    if has_lower_chart:
        kpi_h = min(158.0, area.h * 0.41)
        lower_y = area.y + kpi_h + 12.0
        lower_h = area.bottom - lower_y
    elif has_lower_takeaway:
        lower_h = 84.0
        kpi_h = area.h - lower_h - 14.0
        lower_y = area.y + kpi_h + 14.0
    else:
        kpi_h = area.h
        lower_y = area.bottom
        lower_h = 0.0

    n = len(metrics)
    cols_per_row = int(content.get("columns") or (n if n <= 4 else (3 if n <= 6 else 4)))
    rows_count = (n + cols_per_row - 1) // cols_per_row
    row_gap = 12.0
    each_h = (kpi_h - row_gap * (rows_count - 1)) / rows_count

    for r_idx in range(rows_count):
        row_items = metrics[r_idx * cols_per_row : (r_idx + 1) * cols_per_row]
        ry = area.y + r_idx * (each_h + row_gap)
        rects = grid.split_equal(len(row_items), ry, each_h)

        for c_idx, (met, mrect) in enumerate(zip(row_items, rects, strict=False)):
            gidx = r_idx * cols_per_row + c_idx
            is_hl = bool(met.get("highlight"))
            slide.add(
                ShapeIR(
                    id=f"{sid}_kpi_bg_{gidx}",
                    kind="rect",
                    rect=mrect,
                    fill=tokens.surface_tint if is_hl else tokens.surface_subtle,
                    stroke=tokens.accent_blue if is_hl else tokens.card_border,
                    stroke_width=1.1 if is_hl else 0.75,
                    role="container",
                    z_index=12,
                    allow_overlap=False,
                )
            )
            slide.add(
                ShapeIR(
                    id=f"{sid}_kpi_top_{gidx}",
                    kind="rect",
                    rect=Rect(mrect.x, mrect.y, mrect.w, 3.5),
                    fill=tokens.accent_blue if is_hl else tokens.accent_navy,
                    role="accent",
                    z_index=16,
                    allow_overlap=True,
                )
            )

            inner = mrect.inset(12.0, 12.0, 12.0, 10.0)
            val_str = str(met.get("value", ""))
            unit_str = str(met.get("unit", ""))
            delta_str = str(met.get("delta", ""))
            delta_pos = met.get("delta_positive")

            # Hero number (36-42pt scaled nicely for card width/height)
            hero_h = min(56.0, inner.h * 0.42)
            hero_max = 40.0 if (not has_lower_chart and rows_count == 1) else 34.0
            hero_sz = fit_font_size(
                f"{val_str}{unit_str}",
                inner.w,
                hero_h,
                font_family=tokens.display_font,
                bold=True,
                max_pt=hero_max,
                min_pt=22.0,
                max_lines=1,
            )
            hero_runs = [
                TextRun(
                    text=val_str,
                    font_family=tokens.display_font,
                    font_size=hero_sz,
                    bold=True,
                    color=tokens.accent_blue if is_hl else tokens.text_primary,
                )
            ]
            if unit_str:
                hero_runs.append(
                    TextRun(
                        text=f" {unit_str}",
                        font_family=tokens.body_font,
                        font_size=max(11.0, hero_sz * 0.38),
                        bold=True,
                        color=tokens.text_secondary,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_kpi_val_{gidx}",
                    kind="textbox",
                    rect=Rect(inner.x, inner.y, inner.w, hero_h),
                    paragraphs=[Paragraph(runs=hero_runs, align="left", space_after=0.0)],
                    valign="bottom",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=True,
                )
            )

            cur_y = inner.y + hero_h + 4.0
            # Optional delta pill
            if delta_str:
                if delta_pos is True or (delta_pos is None and delta_str.strip().startswith("+")):
                    pbg, pfg = tokens.positive_bg, tokens.positive
                elif delta_pos is False or (delta_pos is None and delta_str.strip().startswith("-")):
                    pbg, pfg = tokens.negative_bg, tokens.negative
                else:
                    pbg, pfg = tokens.surface_muted, tokens.text_primary
                pw = min(inner.w, max(54.0, estimate_text_width_pt(delta_str, 8.0, tokens.body_font, bold=True) + 14.0))
                slide.add(
                    ShapeIR(
                        id=f"{sid}_kpi_del_{gidx}",
                        kind="round_rect",
                        rect=Rect(inner.x, cur_y, pw, 17.0),
                        fill=pbg,
                        paragraphs=[
                            Paragraph.simple(
                                delta_str,
                                font_family=tokens.body_font,
                                font_size=8.0,
                                bold=True,
                                color=pfg,
                                align="center",
                                space_after=0.0,
                            )
                        ],
                        valign="middle",
                        padding=(3.0, 0.0, 3.0, 0.0),
                        role="badge",
                        z_index=22,
                        allow_overlap=True,
                    )
                )
                cur_y += 22.0

            # Divider rule inside card
            slide.add(
                LineIR(
                    id=f"{sid}_kpi_rule_{gidx}",
                    x1=inner.x,
                    y1=cur_y,
                    x2=inner.right,
                    y2=cur_y,
                    color=tokens.rule_subtle,
                    width=0.6,
                    role="connector",
                    z_index=18,
                )
            )
            cur_y += 6.0

            # Metric label + description
            lbl = str(met.get("label", ""))
            desc = str(met.get("description", ""))
            dparas: list[Paragraph] = []
            if lbl:
                dparas.append(
                    Paragraph.simple(
                        lbl,
                        font_family=tokens.body_font,
                        font_size=10.0,
                        bold=True,
                        color=tokens.text_primary,
                        space_after=3.0,
                    )
                )
            if desc:
                dparas.append(
                    Paragraph.simple(
                        desc,
                        font_family=tokens.body_font,
                        font_size=8.5,
                        color=tokens.text_secondary,
                        space_after=0.0,
                        line_spacing=1.18,
                    )
                )
            if dparas and inner.bottom - cur_y > 12.0:
                slide.add(
                    ShapeIR(
                        id=f"{sid}_kpi_desc_{gidx}",
                        kind="textbox",
                        rect=Rect(inner.x, cur_y, inner.w, max(16.0, inner.bottom - cur_y)),
                        paragraphs=dparas,
                        valign="top",
                        padding=(0.0, 0.0, 0.0, 0.0),
                        role="text",
                        z_index=20,
                        allow_overlap=True,
                    )
                )

    # Lower optional zone
    if has_lower_chart and isinstance(lower_chart, dict):
        slide.extend(build_chart_elements(f"{sid}_kpi_ch", Rect(area.x, lower_y, area.w, lower_h), lower_chart, tokens))
    elif has_lower_takeaway:
        lrect = Rect(area.x, lower_y, area.w, lower_h)
        slide.add(
            ShapeIR(
                id=f"{sid}_kpi_low_bg",
                kind="rect",
                rect=lrect,
                fill=tokens.bg_light,
                stroke=tokens.card_border,
                stroke_width=0.75,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_kpi_low_bar",
                kind="rect",
                rect=Rect(lrect.x, lrect.y, 4.0, lrect.h),
                fill=tokens.accent_navy,
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )
        tparas: list[Paragraph] = []
        if isinstance(lower_takeaway, str):
            tparas.append(Paragraph.simple(lower_takeaway, font_family=tokens.body_font, font_size=10.0, color=tokens.text_body))
        elif isinstance(lower_takeaway, dict):
            if lower_takeaway.get("title"):
                tparas.append(
                    Paragraph.simple(
                        str(lower_takeaway["title"]),
                        font_family=tokens.body_font,
                        font_size=10.0,
                        bold=True,
                        color=tokens.text_primary,
                        space_after=4.0,
                    )
                )
            if lower_takeaway.get("text"):
                tparas.append(
                    Paragraph.simple(
                        str(lower_takeaway["text"]),
                        font_family=tokens.body_font,
                        font_size=9.5,
                        color=tokens.text_body,
                        space_after=0.0,
                    )
                )
            for b in lower_takeaway.get("bullets", []):
                tparas.append(
                    Paragraph.simple(
                        f"•  {b}",
                        font_family=tokens.body_font,
                        font_size=9.2,
                        color=tokens.text_body,
                        space_after=2.5,
                    )
                )
        slide.add(
            ShapeIR(
                id=f"{sid}_kpi_low_tx",
                kind="textbox",
                rect=lrect.inset(14.0, 8.0, 12.0, 8.0),
                paragraphs=tparas,
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )


# ---------------------------------------------------------------------------
# 7. Chart Exhibit (Exhibit N header + chart title/unit + chart + right/bottom insights)
# ---------------------------------------------------------------------------


def _build_chart_exhibit(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
) -> None:
    sid = slide.id
    exhibit_num = str(content.get("exhibit_number", "")).strip()
    chart_title = str(content.get("chart_title", "")).strip()
    unit_sub = str(content.get("unit_subtitle", "")).strip()
    chart_spec = content.get("chart")
    insights = content.get("insights")
    ins_pos = str(content.get("insight_position", "right" if insights else "none")).lower()

    has_insights = bool(insights) and ins_pos in ("right", "bottom")
    if has_insights and ins_pos == "right":
        chart_col, ins_col = grid.split_columns([8, 4], area.y, area.h)
    elif has_insights and ins_pos == "bottom":
        ins_h = 74.0
        chart_col = Rect(area.x, area.y, area.w, area.h - ins_h - 10.0)
        ins_col = Rect(area.x, area.bottom - ins_h, area.w, ins_h)
    else:
        chart_col = area
        ins_col = None

    # Exhibit header block above chart
    cursor_y = chart_col.y
    if exhibit_num or chart_title or unit_sub:
        hdr_paras: list[Paragraph] = []
        if exhibit_num or chart_title:
            runs: list[TextRun] = []
            if exhibit_num:
                runs.append(
                    TextRun(
                        text=f"{exhibit_num}  |  " if chart_title else exhibit_num,
                        font_family=tokens.body_font,
                        font_size=10.5,
                        bold=True,
                        color=tokens.accent_blue,
                    )
                )
            if chart_title:
                runs.append(
                    TextRun(
                        text=chart_title,
                        font_family=tokens.body_font,
                        font_size=11.5,
                        bold=True,
                        color=tokens.text_primary,
                    )
                )
            hdr_paras.append(Paragraph(runs=runs, align="left", space_after=1.5))
        if unit_sub:
            hdr_paras.append(
                Paragraph.simple(
                    unit_sub,
                    font_family=tokens.body_font,
                    font_size=8.8,
                    color=tokens.text_muted,
                    space_after=0.0,
                )
            )
        hdr_h = 32.0 if unit_sub else 19.0
        slide.add(
            ShapeIR(
                id=f"{sid}_ex_hdr",
                kind="textbox",
                rect=Rect(chart_col.x, cursor_y, chart_col.w, hdr_h),
                paragraphs=hdr_paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=24,
                allow_overlap=False,
            )
        )
        cursor_y += hdr_h + 4.0

    chart_area = Rect(chart_col.x, cursor_y, chart_col.w, max(100.0, chart_col.bottom - cursor_y))
    if isinstance(chart_spec, dict):
        slide.extend(build_chart_elements(f"{sid}_ch", chart_area, chart_spec, tokens))

    # Insight callout panel
    if has_insights and ins_col is not None:
        slide.add(
            ShapeIR(
                id=f"{sid}_ins_bg",
                kind="rect",
                rect=ins_col,
                fill=tokens.surface_subtle,
                stroke=tokens.card_border,
                stroke_width=0.75,
                role="container",
                z_index=12,
                allow_overlap=False,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_ins_bar",
                kind="rect",
                rect=Rect(ins_col.x, ins_col.y, ins_col.w, 3.5) if ins_pos == "right" else Rect(ins_col.x, ins_col.y, 4.0, ins_col.h),
                fill=tokens.accent_blue,
                role="accent",
                z_index=16,
                allow_overlap=True,
            )
        )

        ins_inner = ins_col.inset(12.0, 12.0 if ins_pos == "right" else 8.0, 12.0, 10.0)
        iy = ins_inner.y
        if isinstance(insights, dict):
            ins_title = str(insights.get("title", "Key Takeaways"))
            ins_bullets = [str(b) for b in insights.get("bullets", [])]
            callout_metric = insights.get("callout_metric")
        elif isinstance(insights, list):
            ins_title = "Key Takeaways"
            ins_bullets = [str(b) for b in insights]
            callout_metric = None
        else:
            ins_title = "Key Takeaways"
            ins_bullets = [str(insights)]
            callout_metric = None

        if isinstance(callout_metric, dict) and callout_metric.get("value") and ins_pos == "right":
            cm_h = 64.0
            cm_rect = Rect(ins_inner.x, iy, ins_inner.w, cm_h)
            slide.add(
                ShapeIR(
                    id=f"{sid}_ins_cm",
                    kind="rect",
                    rect=cm_rect,
                    fill=tokens.bg_light,
                    stroke=tokens.accent_blue,
                    stroke_width=0.9,
                    paragraphs=[
                        Paragraph.simple(
                            str(callout_metric["value"]),
                            font_family=tokens.display_font,
                            font_size=24.0,
                            bold=True,
                            color=tokens.accent_blue,
                            align="left",
                            space_after=1.0,
                        ),
                        Paragraph.simple(
                            str(callout_metric.get("label", "")),
                            font_family=tokens.body_font,
                            font_size=8.2,
                            color=tokens.text_secondary,
                            align="left",
                            space_after=0.0,
                        ),
                    ],
                    valign="middle",
                    padding=(10.0, 4.0, 8.0, 4.0),
                    role="badge",
                    z_index=20,
                    allow_overlap=True,
                )
            )
            iy += cm_h + 10.0

        iparas = [
            Paragraph.simple(
                ins_title,
                font_family=tokens.body_font,
                font_size=10.5,
                bold=True,
                color=tokens.text_primary,
                space_after=5.0,
            )
        ]
        for b in ins_bullets:
            iparas.append(
                Paragraph.simple(
                    f"•  {b}",
                    font_family=tokens.body_font,
                    font_size=9.0 if ins_pos == "right" else 8.8,
                    color=tokens.text_body,
                    space_after=5.0 if ins_pos == "right" else 2.5,
                    line_spacing=1.18,
                )
            )
        slide.add(
            ShapeIR(
                id=f"{sid}_ins_txt",
                kind="textbox",
                rect=Rect(ins_inner.x, iy, ins_inner.w, max(24.0, ins_inner.bottom - iy)),
                paragraphs=iparas,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=True,
            )
        )


# ---------------------------------------------------------------------------
# Public Deck Compiler
# ---------------------------------------------------------------------------


def compile_deck_ir(
    spec: dict[str, Any],
    tokens: DesignTokens,
    *,
    base_dir: Path | None = None,
) -> DeckIR:
    """Compile a deck_spec.json dictionary into a complete DeckIR."""
    meta = spec.get("meta") if isinstance(spec.get("meta"), dict) else {}
    grid = Grid12(tokens)
    deck = DeckIR(
        title=str(meta.get("title", "McDecksey Executive Presentation")),
        theme=tokens.theme,
        font_mode=tokens.font_mode,
        width_pt=tokens.width_pt,
        height_pt=tokens.height_pt,
        tokens=tokens,
    )

    raw_slides = spec.get("slides", [])
    sections = _resolve_deck_sections(raw_slides, meta)
    current_sec_idx = 0

    for idx, sspec in enumerate(raw_slides, start=1):
        archetype = str(sspec.get("archetype", "multi_column")).strip().lower()
        sid = str(sspec.get("id") or f"s{idx:02d}")
        slide = SlideIR(
            index=idx,
            id=sid,
            archetype=archetype,
            background=tokens.bg_light,
            notes=str(sspec.get("notes") or ""),
            meta={
                "action_title": sspec.get("action_title", ""),
                "raw_spec": sspec,
            },
        )
        content = _get_content(sspec)

        if archetype == "cover_dark":
            _build_cover(slide, sspec, meta, grid, tokens, dark=True)
            if meta.get("logo"):
                slide.add(_make_image_ir(f"{sid}_logo", Rect(grid.w - grid.margin_right - 96.0, 28.0, 96.0, 28.0), meta["logo"], z_index=24))
        elif archetype == "cover_light":
            _build_cover(slide, sspec, meta, grid, tokens, dark=False)
            if meta.get("logo"):
                slide.add(_make_image_ir(f"{sid}_logo", Rect(grid.w - grid.margin_right - 96.0, 28.0, 96.0, 28.0), meta["logo"], z_index=24))
        elif archetype == "closing_cta":
            build_closing_cta(slide, sspec, meta, grid, tokens)
            if meta.get("logo"):
                slide.add(_make_image_ir(f"{sid}_logo", Rect(grid.w - grid.margin_right - 96.0, 28.0, 96.0, 28.0), meta["logo"], z_index=24))
        elif archetype == "section_divider":
            sec_title = str(content.get("section_title") or content.get("title") or sspec.get("action_title") or "").strip()
            for si, sec in enumerate(sections):
                if sec.lower() == sec_title.lower():
                    current_sec_idx = si
                    break
            _build_section_divider(slide, sspec, grid, tokens)
        else:
            active_sec = _match_section_index(sspec, sections, current_sec_idx)
            if active_sec >= 0:
                current_sec_idx = active_sec
            area = _add_standard_chrome(
                slide,
                sspec,
                meta,
                grid,
                tokens,
                sections=sections,
                active_section_idx=active_sec,
            )
            if archetype == "executive_summary":
                _build_executive_summary(slide, area, content, tokens)
            elif archetype == "multi_column":
                _build_multi_column(slide, area, content, grid, tokens)
            elif archetype == "kpi_metric_callouts":
                _build_kpi_callouts(slide, area, content, grid, tokens)
            elif archetype == "chart_exhibit":
                if isinstance(content.get("chart"), dict) and "data_ref" in content["chart"]:
                    content = dict(content)
                    content["chart"] = hydrate_chart_data_ref(content["chart"], base_dir=base_dir)
                _build_chart_exhibit(slide, area, content, grid, tokens)
            elif archetype == "diagram_process_chevrons":
                slide.extend(build_process_chevrons(sid, area, content, tokens))
            elif archetype == "diagram_issue_tree":
                slide.extend(build_issue_tree(sid, area, content, tokens))
            elif archetype == "diagram_matrix_2x2":
                slide.extend(build_matrix_2x2(sid, area, content, tokens))
            elif archetype == "diagram_layered_stack":
                slide.extend(build_layered_stack(sid, area, content, tokens))
            elif archetype == "diagram_transformation_shift":
                slide.extend(build_transformation_shift(sid, area, content, tokens))
            elif archetype == "diagram_gantt_roadmap":
                slide.extend(build_gantt_roadmap(sid, area, content, tokens))
            elif archetype == "diagram_porters_five_forces":
                slide.extend(build_porters_five_forces(sid, area, content, tokens))
            elif archetype == "diagram_matrix_3x3":
                slide.extend(build_matrix_3x3(sid, area, content, tokens))
            elif archetype == "diagram_tam_sam_som":
                slide.extend(build_tam_sam_som(sid, area, content, tokens))
            elif archetype == "diagram_funnel":
                slide.extend(build_funnel(sid, area, content, tokens))
            elif archetype == "diagram_swot_tows":
                slide.extend(build_swot_tows(sid, area, content, tokens))
            elif archetype == "diagram_business_model_canvas":
                slide.extend(build_business_model_canvas(sid, area, content, tokens))
            elif archetype == "diagram_fishbone":
                slide.extend(build_fishbone(sid, area, content, tokens))
            elif archetype == "diagram_hub_and_spoke":
                slide.extend(build_hub_and_spoke(sid, area, content, tokens))
            elif archetype == "comparison_table":
                if "data_ref" in content:
                    content = hydrate_table_data_ref(content, base_dir=base_dir)
                slide.extend(build_table_elements(sid, area, content, tokens))
            elif archetype == "quote_pullout":
                build_quote_pullout(slide, area, content, tokens)
            elif archetype == "pricing_tiers":
                build_pricing_tiers(slide, area, content, tokens)
            elif archetype == "team_grid":
                build_team_grid(slide, area, content, tokens)
            elif archetype == "logo_traction_wall":
                build_logo_traction_wall(slide, area, content, tokens)
            elif archetype == "product_showcase":
                build_product_showcase(slide, area, content, tokens)
            else:
                raise ValueError(
                    f"Slide {idx} ({sid}): unknown archetype '{archetype}'. "
                    f"Supported: {', '.join(SUPPORTED_ARCHETYPES)}"
                )

        # Stable painter's-algorithm z-order
        slide.elements.sort(key=lambda e: getattr(e, "z_index", 10))
        deck.slides.append(slide)

    return deck
