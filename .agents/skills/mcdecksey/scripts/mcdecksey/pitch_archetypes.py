"""Six unslopped, McKinsey-restrained executive & pitch-deck slide archetypes.

Design discipline (unslop + consulting restraint):
  - Open whitespace and quiet 0.5pt hairline dividers instead of repetitive boxed cards.
  - One focal element per slide; no decorative rounded pill badges or stacked card rows.
  - Sentence-case hierarchy; consistent spacing rhythm.

Archetypes:
  - quote_pullout
  - pricing_tiers
  - team_grid
  - logo_traction_wall
  - product_showcase
  - closing_cta
"""

from __future__ import annotations

from typing import Any

from .ir import Grid12, ImageIR, LineIR, Paragraph, Rect, ShapeIR, SlideIR, TextRun, fit_font_size
from .tokens import DesignTokens, blend_hex, contrast_text_color


def _make_image_ir(
    elem_id: str,
    rect: Rect,
    spec: Any,
    *,
    border_color: str | None = None,
    border_width: float = 0.0,
    z_index: int = 16,
) -> ImageIR:
    if isinstance(spec, dict):
        path = spec.get("path")
        url = spec.get("url")
        fit = str(spec.get("fit") or "contain")
        alt = str(spec.get("alt") or spec.get("caption") or "")
    else:
        raw = str(spec or "").strip()
        if raw.lower().startswith(("http://", "https://")):
            path, url = None, raw
        else:
            path, url = raw or None, None
        fit, alt = "contain", ""
    return ImageIR(
        id=elem_id,
        rect=rect,
        path=str(path) if path else None,
        url=str(url) if url else None,
        fit=fit,
        alt_text=alt,
        border_color=border_color,
        border_width=border_width,
        z_index=z_index,
        allow_overlap=False,
    )


def build_quote_pullout(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    """Editorial serif quote framed by quiet hairlines, attribution, and optional proof KPI."""
    sid = slide.id
    quote = str(content.get("quote") or content.get("text") or "").strip()
    attribution = str(content.get("attribution") or content.get("author") or "").strip()
    role_org = str(content.get("role") or content.get("organization") or "").strip()
    proof = content.get("proof_metric") if isinstance(content.get("proof_metric"), dict) else None

    has_proof = bool(proof and proof.get("value"))
    quote_w = area.w * 0.66 if has_proof else area.w * 0.84
    qx = area.x + (0.0 if has_proof else (area.w - quote_w) / 2.0)
    qy = area.y + 40.0
    qh = area.h - 80.0

    # Quiet top accent hairline and bottom hairline
    slide.add(
        LineIR(
            id=f"{sid}_q_top_rule",
            x1=qx,
            y1=qy,
            x2=qx + 56.0,
            y2=qy,
            color=tokens.accent_blue,
            width=2.0,
            role="accent",
            z_index=12,
        )
    )
    slide.add(
        LineIR(
            id=f"{sid}_q_bot_rule",
            x1=qx,
            y1=qy + qh,
            x2=qx + quote_w,
            y2=qy + qh,
            color=tokens.rule_subtle,
            width=0.5,
            role="chrome",
            z_index=12,
        )
    )

    q_display = f'"{quote}"' if quote and not quote.startswith(('"', "\u201c")) else quote
    q_size = fit_font_size(q_display, quote_w - 8.0, qh - 84.0, font_family=tokens.display_font, max_pt=25.0, min_pt=15.0)
    slide.add(
        ShapeIR(
            id=f"{sid}_q_text",
            kind="textbox",
            rect=Rect(qx, qy + 18.0, quote_w, qh - 82.0),
            paragraphs=[
                Paragraph.simple(
                    q_display,
                    font_family=tokens.display_font,
                    font_size=q_size,
                    italic=True,
                    color=tokens.text_primary,
                    align="left",
                    line_spacing=1.28,
                    space_after=0.0,
                )
            ],
            valign="middle",
            padding=(0.0, 2.0, 0.0, 2.0),
            role="text",
            z_index=20,
            allow_overlap=False,
        )
    )

    attr_lines = []
    if attribution:
        attr_lines.append(
            Paragraph.simple(
                attribution,
                font_family=tokens.body_font,
                font_size=10.8,
                bold=True,
                color=tokens.text_primary,
                align="left",
                space_after=2.0,
            )
        )
    if role_org:
        attr_lines.append(
            Paragraph.simple(
                role_org,
                font_family=tokens.body_font,
                font_size=9.2,
                color=tokens.text_secondary,
                align="left",
                space_after=0.0,
            )
        )
    if attr_lines:
        slide.add(
            ShapeIR(
                id=f"{sid}_q_attr",
                kind="textbox",
                rect=Rect(qx, qy + qh - 54.0, quote_w, 44.0),
                paragraphs=attr_lines,
                valign="bottom",
                padding=(0.0, 2.0, 0.0, 2.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

    if has_proof and proof is not None:
        div_x = qx + quote_w + 24.0
        px = div_x + 24.0
        pw = area.right - px
        # Vertical hairline separator instead of a heavy bordered box
        slide.add(
            LineIR(
                id=f"{sid}_q_vdiv",
                x1=div_x,
                y1=qy,
                x2=div_x,
                y2=qy + qh,
                color=tokens.rule_subtle,
                width=0.75,
                role="chrome",
                z_index=12,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_q_proof_val",
                kind="textbox",
                rect=Rect(px, qy + 36.0, pw, 56.0),
                paragraphs=[
                    Paragraph.simple(
                        str(proof.get("value", "")),
                        font_family=tokens.display_font,
                        font_size=38.0,
                        bold=True,
                        color=tokens.accent_blue,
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
        slide.add(
            ShapeIR(
                id=f"{sid}_q_proof_lbl",
                kind="textbox",
                rect=Rect(px, qy + 98.0, pw, qh - 110.0),
                paragraphs=[
                    Paragraph.simple(
                        str(proof.get("label", "")),
                        font_family=tokens.body_font,
                        font_size=10.0,
                        color=tokens.text_secondary,
                        align="left",
                        line_spacing=1.25,
                        space_after=0.0,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )


def build_pricing_tiers(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    """Open hairline-divided tier columns where only the recommended tier carries a subtle tint."""
    sid = slide.id
    tiers = content.get("tiers", [])[:4]
    if not tiers:
        return

    n = len(tiers)
    gap = 16.0
    col_w = (area.w - gap * (n - 1)) / n

    for idx, tier in enumerate(tiers):
        tx = area.x + idx * (col_w + gap)
        ty = area.y + 8.0
        th = area.h - 14.0
        is_hl = bool(tier.get("highlight", False))

        # Only the focal tier gets a subtle tint surface; other tiers sit cleanly on the canvas
        if is_hl:
            slide.add(
                ShapeIR(
                    id=f"{sid}_tier_{idx}_bg",
                    kind="rect",
                    rect=Rect(tx, ty, col_w, th),
                    fill=tokens.surface_tint,
                    role="card",
                    z_index=10,
                    allow_overlap=True,
                )
            )
        elif idx > 0 and not bool(tiers[idx - 1].get("highlight", False)):
            slide.add(
                LineIR(
                    id=f"{sid}_tier_{idx}_vdiv",
                    x1=tx - gap / 2.0,
                    y1=ty + 8.0,
                    x2=tx - gap / 2.0,
                    y2=ty + th - 8.0,
                    color=tokens.rule_subtle,
                    width=0.5,
                    role="chrome",
                    z_index=12,
                )
            )

        # Crisp top rule: focal accent on highlighted tier, quiet dark rule on others
        slide.add(
            LineIR(
                id=f"{sid}_tier_{idx}_bar",
                x1=tx,
                y1=ty,
                x2=tx + col_w,
                y2=ty,
                color=tokens.accent_blue if is_hl else tokens.bg_dark,
                width=2.5 if is_hl else 1.0,
                role="accent",
                z_index=14,
            )
        )

        pad_x = 12.0 if is_hl else 4.0
        inner_w = col_w - pad_x * 2.0
        cursor_y = ty + 14.0

        # Quiet text kicker for recommended tier (no loud rounded pill badge)
        badge = str(tier.get("badge") or ("Recommended" if is_hl else "")).strip()
        if badge:
            slide.add(
                ShapeIR(
                    id=f"{sid}_tier_{idx}_badge",
                    kind="textbox",
                    rect=Rect(tx + pad_x, cursor_y, inner_w, 14.0),
                    paragraphs=[
                        Paragraph.simple(
                            badge,
                            font_family=tokens.body_font,
                            font_size=8.2,
                            bold=True,
                            color=tokens.accent_blue if is_hl else tokens.text_muted,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=18,
                    allow_overlap=False,
                )
            )
            cursor_y += 18.0
        else:
            cursor_y += 18.0

        slide.add(
            ShapeIR(
                id=f"{sid}_tier_{idx}_name",
                kind="textbox",
                rect=Rect(tx + pad_x, cursor_y, inner_w, 22.0),
                paragraphs=[
                    Paragraph.simple(
                        str(tier.get("name", f"Tier {idx + 1}")),
                        font_family=tokens.body_font,
                        font_size=12.5,
                        bold=True,
                        color=tokens.text_primary,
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
        cursor_y += 24.0

        price_str = str(tier.get("price", ""))
        period_str = str(tier.get("period", ""))
        price_runs = [
            TextRun(
                text=price_str,
                font_family=tokens.display_font,
                font_size=24.0,
                bold=True,
                color=tokens.accent_blue if is_hl else tokens.text_primary,
            )
        ]
        if period_str:
            price_runs.append(
                TextRun(
                    text=f" {period_str}",
                    font_family=tokens.body_font,
                    font_size=9.2,
                    color=tokens.text_muted,
                )
            )
        slide.add(
            ShapeIR(
                id=f"{sid}_tier_{idx}_price",
                kind="textbox",
                rect=Rect(tx + pad_x, cursor_y, inner_w, 34.0),
                paragraphs=[Paragraph(runs=price_runs, align="left", space_after=0.0)],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )
        cursor_y += 40.0

        slide.add(
            LineIR(
                id=f"{sid}_tier_{idx}_rule",
                x1=tx + pad_x,
                y1=cursor_y,
                x2=tx + col_w - pad_x,
                y2=cursor_y,
                color=tokens.rule_subtle,
                width=0.5,
                role="chrome",
                z_index=15,
            )
        )
        cursor_y += 12.0

        features = tier.get("features") or tier.get("bullets") or []
        feat_paras = [
            Paragraph.simple(
                f"\u2014  {feat}",
                font_family=tokens.body_font,
                font_size=9.5 if tokens.density_mode == "reading_first" else 10.5,
                color=tokens.text_body,
                align="left",
                line_spacing=1.24,
                space_after=6.0,
            )
            for feat in features[:7]
        ]
        cta = str(tier.get("cta") or "").strip()
        feat_h = max(40.0, (ty + th - (34.0 if cta else 12.0)) - cursor_y)
        if feat_paras:
            slide.add(
                ShapeIR(
                    id=f"{sid}_tier_{idx}_feats",
                    kind="textbox",
                    rect=Rect(tx + pad_x, cursor_y, inner_w, feat_h),
                    paragraphs=feat_paras,
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )
        if cta:
            slide.add(
                LineIR(
                    id=f"{sid}_tier_{idx}_ctarule",
                    x1=tx + pad_x,
                    y1=ty + th - 30.0,
                    x2=tx + col_w - pad_x,
                    y2=ty + th - 30.0,
                    color=tokens.rule_subtle,
                    width=0.5,
                    role="chrome",
                    z_index=16,
                )
            )
            slide.add(
                ShapeIR(
                    id=f"{sid}_tier_{idx}_cta",
                    kind="textbox",
                    rect=Rect(tx + pad_x, ty + th - 26.0, inner_w, 20.0),
                    paragraphs=[
                        Paragraph.simple(
                            cta,
                            font_family=tokens.body_font,
                            font_size=9.0,
                            bold=True,
                            color=tokens.accent_blue if is_hl else tokens.text_secondary,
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


def build_team_grid(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    """Open editorial leadership grid (2 to 6 members) framed by top hairlines, no heavy boxes."""
    sid = slide.id
    members = content.get("members", [])[:6]
    if not members:
        return

    n = len(members)
    cols = 3 if n >= 5 or n == 3 else (2 if n in (2, 4) else 4)
    rows = (n + cols - 1) // cols
    gap_x, gap_y = 22.0, 18.0
    card_w = (area.w - gap_x * (cols - 1)) / cols
    card_h = (area.h - gap_y * (rows - 1) - 8.0) / rows

    for idx, m in enumerate(members):
        r = idx // cols
        c = idx % cols
        cx = area.x + c * (card_w + gap_x)
        cy = area.y + 6.0 + r * (card_h + gap_y)
        is_hl = bool(m.get("highlight", False))

        # Quiet top hairline rule instead of boxed card container
        slide.add(
            LineIR(
                id=f"{sid}_tm_{idx}_rule",
                x1=cx,
                y1=cy,
                x2=cx + card_w,
                y2=cy,
                color=tokens.accent_blue if is_hl else tokens.rule_subtle,
                width=1.75 if is_hl else 0.75,
                role="accent" if is_hl else "chrome",
                z_index=12,
            )
        )
        avatar_d = 40.0
        ax = cx
        ay = cy + 12.0
        if m.get("image"):
            slide.add(
                _make_image_ir(
                    f"{sid}_tm_{idx}_img",
                    Rect(ax, ay, avatar_d, avatar_d),
                    m["image"],
                    border_color=tokens.rule_subtle,
                    border_width=0.5,
                    z_index=16,
                )
            )
        else:
            name_str = str(m.get("name", "TM"))
            initials = str(
                m.get("initials") or "".join(w[0].upper() for w in name_str.split()[:2]) or "TM"
            )
            av_fill = tokens.accent_blue if is_hl else tokens.bg_dark
            slide.add(
                ShapeIR(
                    id=f"{sid}_tm_{idx}_av",
                    kind="ellipse",
                    rect=Rect(ax, ay, avatar_d, avatar_d),
                    fill=av_fill,
                    paragraphs=[
                        Paragraph.simple(
                            initials,
                            font_family=tokens.body_font,
                            font_size=12.5,
                            bold=True,
                            color=contrast_text_color(av_fill),
                            align="center",
                            space_after=0.0,
                        )
                    ],
                    valign="middle",
                    role="badge",
                    z_index=16,
                    allow_overlap=False,
                )
            )

        tx = ax + avatar_d + 12.0
        tw = cx + card_w - tx
        slide.add(
            ShapeIR(
                id=f"{sid}_tm_{idx}_hdr",
                kind="textbox",
                rect=Rect(tx, ay, tw, avatar_d),
                paragraphs=[
                    Paragraph.simple(
                        str(m.get("name", "")),
                        font_family=tokens.body_font,
                        font_size=11.5,
                        bold=True,
                        color=tokens.text_primary,
                        align="left",
                        space_after=2.0,
                    ),
                    Paragraph.simple(
                        str(m.get("role", "")),
                        font_family=tokens.body_font,
                        font_size=9.2,
                        bold=is_hl,
                        color=tokens.accent_blue if is_hl else tokens.text_secondary,
                        align="left",
                        space_after=0.0,
                    ),
                ],
                valign="middle",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

        creds = m.get("credentials") or m.get("bullets") or []
        if creds:
            body_y = ay + avatar_d + 10.0
            body_h = max(24.0, cy + card_h - body_y - 4.0)
            slide.add(
                ShapeIR(
                    id=f"{sid}_tm_{idx}_bio",
                    kind="textbox",
                    rect=Rect(cx, body_y, card_w, body_h),
                    paragraphs=[
                        Paragraph.simple(
                            f"\u2014  {item}",
                            font_family=tokens.body_font,
                            font_size=9.2,
                            color=tokens.text_body,
                            align="left",
                            line_spacing=1.22,
                            space_after=4.0,
                        )
                        for item in creds[:4]
                    ],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )


def build_logo_traction_wall(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    """Borderless hairline-divided traction KPI strip above a clean typographic/logo grid."""
    sid = slide.id
    metrics = content.get("metrics", [])[:4]
    logos = content.get("logos", [])[:12]

    cursor_y = area.y + 8.0
    if metrics:
        mh = 88.0
        gap = 18.0
        mw = (area.w - gap * (len(metrics) - 1)) / len(metrics)
        for i, m in enumerate(metrics):
            mx = area.x + i * (mw + gap)
            is_hl = bool(m.get("highlight", i == 0))
            if i > 0:
                slide.add(
                    LineIR(
                        id=f"{sid}_tr_m{i}_vdiv",
                        x1=mx - gap / 2.0,
                        y1=cursor_y + 8.0,
                        x2=mx - gap / 2.0,
                        y2=cursor_y + mh - 8.0,
                        color=tokens.rule_subtle,
                        width=0.5,
                        role="chrome",
                        z_index=12,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_tr_m{i}_val",
                    kind="textbox",
                    rect=Rect(mx, cursor_y + 4.0, mw, 44.0),
                    paragraphs=[
                        Paragraph.simple(
                            str(m.get("value", "")),
                            font_family=tokens.display_font,
                            font_size=32.0,
                            bold=True,
                            color=tokens.accent_blue if is_hl else tokens.text_primary,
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
            slide.add(
                ShapeIR(
                    id=f"{sid}_tr_m{i}_lbl",
                    kind="textbox",
                    rect=Rect(mx, cursor_y + 52.0, mw, 30.0),
                    paragraphs=[
                        Paragraph.simple(
                            str(m.get("label", "")),
                            font_family=tokens.body_font,
                            font_size=9.2,
                            color=tokens.text_secondary,
                            align="left",
                            space_after=0.0,
                        )
                    ],
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )
        cursor_y += mh + 10.0
        slide.add(
            LineIR(
                id=f"{sid}_tr_hdiv",
                x1=area.x,
                y1=cursor_y,
                x2=area.right,
                y2=cursor_y,
                color=tokens.rule_subtle,
                width=0.75,
                role="chrome",
                z_index=12,
            )
        )
        cursor_y += 14.0

    wall_label = str(content.get("wall_title") or "Select customers and partners")
    slide.add(
        ShapeIR(
            id=f"{sid}_tr_wlbl",
            kind="textbox",
            rect=Rect(area.x, cursor_y, area.w, 16.0),
            paragraphs=[
                Paragraph.simple(
                    wall_label,
                    font_family=tokens.body_font,
                    font_size=9.0,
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
    cursor_y += 24.0

    if not logos:
        return
    cols = 4 if len(logos) > 6 else 3
    rows = (len(logos) + cols - 1) // cols
    gx, gy = 16.0, 14.0
    tw = (area.w - gx * (cols - 1)) / cols
    th = max(44.0, (area.bottom - cursor_y - gy * (rows - 1) - 4.0) / rows)

    for idx, item in enumerate(logos):
        r = idx // cols
        c = idx % cols
        lx = area.x + c * (tw + gx)
        ly = cursor_y + r * (th + gy)
        # Quiet hairline bottom rule per logo cell instead of 12 boxed cards
        slide.add(
            LineIR(
                id=f"{sid}_lg_{idx}_rule",
                x1=lx,
                y1=ly + th,
                x2=lx + tw,
                y2=ly + th,
                color=tokens.rule_subtle,
                width=0.5,
                role="chrome",
                z_index=12,
            )
        )
        if isinstance(item, dict) and (item.get("path") or item.get("url")):
            slide.add(
                _make_image_ir(
                    f"{sid}_lg_{idx}_img",
                    Rect(lx + 8.0, ly + 6.0, tw - 16.0, th - 14.0),
                    item,
                    z_index=16,
                )
            )
        else:
            name = item.get("name", "") if isinstance(item, dict) else str(item)
            sub = item.get("segment", "") if isinstance(item, dict) else ""
            paras = [
                Paragraph.simple(
                    str(name),
                    font_family=tokens.body_font,
                    font_size=11.5,
                    bold=True,
                    color=tokens.text_primary,
                    align="left",
                    space_after=2.0 if sub else 0.0,
                )
            ]
            if sub:
                paras.append(
                    Paragraph.simple(
                        str(sub),
                        font_family=tokens.body_font,
                        font_size=8.2,
                        color=tokens.text_muted,
                        align="left",
                        space_after=0.0,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_lg_{idx}_txt",
                    kind="textbox",
                    rect=Rect(lx, ly + 4.0, tw, th - 10.0),
                    paragraphs=paras,
                    valign="middle",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )


def build_product_showcase(
    slide: SlideIR,
    area: Rect,
    content: dict[str, Any],
    tokens: DesignTokens,
) -> None:
    """Split layout with one focal product visual and quiet hairline-separated feature rows."""
    sid = slide.id
    img_side = str(content.get("image_side") or "right").strip().lower()
    gap = 24.0
    left_w = (area.w - gap) * (0.40 if img_side == "right" else 0.60)
    right_w = area.w - gap - left_w

    text_rect = Rect(area.x, area.y + 6.0, left_w if img_side == "right" else right_w, area.h - 12.0)
    img_rect = Rect(
        area.x + left_w + gap if img_side == "right" else area.x,
        area.y + 6.0,
        right_w if img_side == "right" else left_w,
        area.h - 12.0,
    )
    if img_side == "left":
        text_rect = Rect(area.x + left_w + gap, area.y + 6.0, right_w, area.h - 12.0)

    # One focal visual frame
    caption = str(content.get("image_caption") or "").strip()
    frame_h = img_rect.h - (22.0 if caption else 0.0)
    slide.add(
        ShapeIR(
            id=f"{sid}_prod_frame",
            kind="rect",
            rect=Rect(img_rect.x, img_rect.y, img_rect.w, frame_h),
            fill=tokens.surface_subtle,
            stroke=tokens.rule_subtle,
            stroke_width=0.5,
            role="card",
            z_index=10,
            allow_overlap=True,
        )
    )
    slide.add(
        _make_image_ir(
            f"{sid}_prod_img",
            Rect(img_rect.x + 8.0, img_rect.y + 8.0, img_rect.w - 16.0, frame_h - 16.0),
            content.get("image") or {"alt": "Product UI Mockup"},
            z_index=16,
        )
    )
    if caption:
        slide.add(
            ShapeIR(
                id=f"{sid}_prod_cap",
                kind="textbox",
                rect=Rect(img_rect.x, img_rect.y + frame_h + 4.0, img_rect.w, 16.0),
                paragraphs=[
                    Paragraph.simple(
                        caption,
                        font_family=tokens.body_font,
                        font_size=8.2,
                        italic=True,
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

    # Open hairline-separated feature rows (no stacked bordered boxes)
    features = content.get("features") or []
    if not features:
        return
    n = min(4, len(features))
    fgap = 8.0
    fh = (text_rect.h - fgap * (n - 1)) / n
    for i, feat in enumerate(features[:n]):
        fy = text_rect.y + i * (fh + fgap)
        is_hl = bool(feat.get("highlight", i == 0)) if isinstance(feat, dict) else False
        ftitle = str(feat.get("title", f"Capability {i + 1}")) if isinstance(feat, dict) else str(feat)
        fdetail = str(feat.get("detail") or feat.get("description") or "") if isinstance(feat, dict) else ""
        fmetric = str(feat.get("metric") or "") if isinstance(feat, dict) else ""

        slide.add(
            LineIR(
                id=f"{sid}_pf_{i}_rule",
                x1=text_rect.x,
                y1=fy,
                x2=text_rect.right,
                y2=fy,
                color=tokens.accent_blue if is_hl else tokens.rule_subtle,
                width=1.75 if is_hl else 0.5,
                role="accent" if is_hl else "chrome",
                z_index=12,
            )
        )
        title_runs = [
            TextRun(
                text=ftitle,
                font_family=tokens.body_font,
                font_size=11.0,
                bold=True,
                color=tokens.text_primary,
            )
        ]
        if fmetric:
            title_runs.append(
                TextRun(
                    text=f"   {fmetric}",
                    font_family=tokens.body_font,
                    font_size=9.5,
                    bold=True,
                    color=tokens.accent_blue if is_hl else tokens.text_muted,
                )
            )
        paras = [Paragraph(runs=title_runs, align="left", space_after=4.0 if fdetail else 0.0)]
        if fdetail:
            paras.append(
                Paragraph.simple(
                    fdetail,
                    font_family=tokens.body_font,
                    font_size=9.4,
                    color=tokens.text_body,
                    align="left",
                    line_spacing=1.22,
                    space_after=0.0,
                )
            )
        slide.add(
            ShapeIR(
                id=f"{sid}_pf_{i}_txt",
                kind="textbox",
                rect=Rect(text_rect.x, fy + 8.0, text_rect.w, fh - 10.0),
                paragraphs=paras,
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )


def build_closing_cta(
    slide: SlideIR,
    slide_spec: dict[str, Any],
    meta: dict[str, Any],
    grid: Grid12,
    tokens: DesignTokens,
) -> None:
    """Full-bleed dark or light executive closing slide with clean hairline next-step columns."""
    sid = slide.id
    c = slide_spec.get("content") if isinstance(slide_spec.get("content"), dict) else slide_spec
    dark = bool(c.get("dark", True))
    slide.background = tokens.bg_dark if dark else tokens.bg_light

    ink_primary = tokens.text_inverse if dark else tokens.text_primary
    ink_muted = tokens.text_inverse_muted if dark else tokens.text_secondary
    accent_hl = tokens.accent_on_dark if dark else tokens.accent_blue
    rule_col = blend_hex(tokens.bg_dark, "#FFFFFF", 0.22) if dark else tokens.rule_subtle

    # Left vertical accent bar matching cover_dark grammar
    slide.add(
        ShapeIR(
            id=f"{sid}_close_bar",
            kind="rect",
            rect=Rect(0.0, 0.0, 12.0, grid.h),
            fill=tokens.accent_blue,
            role="accent",
            z_index=10,
            allow_overlap=False,
        )
    )

    kicker = str(c.get("kicker") or slide_spec.get("kicker") or "Next steps").strip()
    headline = str(c.get("title") or slide_spec.get("action_title") or "Ready to proceed")
    subtitle = str(c.get("subtitle") or slide_spec.get("subtitle") or "")

    slide.add(
        ShapeIR(
            id=f"{sid}_close_kicker",
            kind="textbox",
            rect=Rect(54.0, 72.0, grid.w - 108.0, 18.0),
            paragraphs=[
                Paragraph.simple(
                    kicker,
                    font_family=tokens.body_font,
                    font_size=9.5,
                    bold=True,
                    color=accent_hl,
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
    slide.add(
        ShapeIR(
            id=f"{sid}_close_title",
            kind="textbox",
            rect=Rect(54.0, 98.0, grid.w - 108.0, 86.0),
            paragraphs=[
                Paragraph.simple(
                    headline,
                    font_family=tokens.display_font,
                    font_size=fit_font_size(headline, grid.w - 108.0, 86.0, font_family=tokens.display_font, bold=True, max_pt=34.0, min_pt=22.0),
                    bold=True,
                    color=ink_primary,
                    align="left",
                    line_spacing=1.15,
                    space_after=0.0,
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
                id=f"{sid}_close_sub",
                kind="textbox",
                rect=Rect(54.0, 186.0, grid.w - 140.0, 44.0),
                paragraphs=[
                    Paragraph.simple(
                        subtitle,
                        font_family=tokens.body_font,
                        font_size=13.0,
                        color=ink_muted,
                        align="left",
                        line_spacing=1.25,
                        space_after=0.0,
                    )
                ],
                valign="top",
                padding=(0.0, 0.0, 0.0, 0.0),
                role="text",
                z_index=20,
                allow_overlap=False,
            )
        )

    steps = c.get("next_steps") or c.get("actions") or []
    if steps:
        n = min(3, len(steps))
        gap = 24.0
        sw = (grid.w - 108.0 - gap * (n - 1)) / n
        sy = 262.0
        sh = 140.0
        for i, st in enumerate(steps[:n]):
            sx = 54.0 + i * (sw + gap)
            st_title = str(st.get("title", f"Step {i + 1}")) if isinstance(st, dict) else str(st)
            st_detail = str(st.get("detail") or st.get("owner") or "") if isinstance(st, dict) else ""
            # Open column with crisp top hairline rule (no boxed cards)
            slide.add(
                LineIR(
                    id=f"{sid}_cs_{i}_bar",
                    x1=sx,
                    y1=sy,
                    x2=sx + sw,
                    y2=sy,
                    color=accent_hl if i == 0 else rule_col,
                    width=2.0 if i == 0 else 0.75,
                    role="accent" if i == 0 else "chrome",
                    z_index=14,
                )
            )
            paras = [
                Paragraph.simple(
                    f"0{i + 1}  {st_title}",
                    font_family=tokens.body_font,
                    font_size=11.0,
                    bold=True,
                    color=ink_primary,
                    align="left",
                    space_after=6.0,
                )
            ]
            if st_detail:
                paras.append(
                    Paragraph.simple(
                        st_detail,
                        font_family=tokens.body_font,
                        font_size=9.5,
                        color=ink_muted,
                        align="left",
                        line_spacing=1.24,
                        space_after=0.0,
                    )
                )
            slide.add(
                ShapeIR(
                    id=f"{sid}_cs_{i}_txt",
                    kind="textbox",
                    rect=Rect(sx, sy + 12.0, sw, sh - 16.0),
                    paragraphs=paras,
                    valign="top",
                    padding=(0.0, 0.0, 0.0, 0.0),
                    role="text",
                    z_index=20,
                    allow_overlap=False,
                )
            )

    contact = str(c.get("contact") or meta.get("author") or "").strip()
    if contact:
        slide.add(
            LineIR(
                id=f"{sid}_close_rule",
                x1=54.0,
                y1=458.0,
                x2=grid.w - 54.0,
                y2=458.0,
                color=rule_col,
                width=0.75,
                role="chrome",
                z_index=16,
            )
        )
        slide.add(
            ShapeIR(
                id=f"{sid}_close_contact",
                kind="textbox",
                rect=Rect(54.0, 470.0, grid.w - 108.0, 26.0),
                paragraphs=[
                    Paragraph.simple(
                        contact,
                        font_family=tokens.body_font,
                        font_size=9.5,
                        color=ink_muted,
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
