#!/usr/bin/env python3
"""Inspect existing PowerPoint (.pptx) decks and extract corporate theme tokens.

Subcommands:
  audit          Analyze an existing .pptx for dimensions, fonts, text density, charts, and placeholder leaks.
  extract-style  Extract theme colors (dk1/dk2/accent1..6) and fonts from a corporate .pptx into style_tokens.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from pptx import Presentation

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from mcdecksey.tokens import (  # noqa: E402
    blend_hex,
    build_color_presets_catalog,
    locate_default_tokens_file,
    normalize_hex,
    relative_luminance,
)

PLACEHOLDER_RE = re.compile(r"\b(?:lorem ipsum|tbd|todo:|placeholder)\b|\[insert\b", re.IGNORECASE)
DRAWING_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def audit_pptx(pptx_path: Path) -> dict[str, Any]:
    """Produce a structured diagnostic report for an existing .pptx presentation."""
    prs = Presentation(str(pptx_path))
    w_in = round(prs.slide_width.inches, 3)
    h_in = round(prs.slide_height.inches, 3)
    fonts: Counter[str] = Counter()
    slides_report: list[dict[str, Any]] = []
    issues: list[str] = []

    for idx, slide in enumerate(prs.slides, start=1):
        texts: list[str] = []
        n_charts = 0
        n_tables = 0
        n_images = 0
        slide_placeholders: list[str] = []

        for shp in slide.shapes:
            if shp.has_chart:
                n_charts += 1
            if shp.has_table:
                n_tables += 1
            if shp.shape_type == 13:  # PICTURE
                n_images += 1
            if shp.has_text_frame:
                for p in shp.text_frame.paragraphs:
                    ptxt = p.text.strip()
                    if ptxt:
                        texts.append(ptxt)
                        if PLACEHOLDER_RE.search(ptxt):
                            slide_placeholders.append(ptxt[:60])
                    for run in p.runs:
                        if run.font.name:
                            fonts[run.font.name] += 1

        word_count = sum(len(t.split()) for t in texts)
        has_notes = bool(slide.has_notes_slide and slide.notes_slide.notes_text_frame.text.strip())
        first_line = texts[0] if texts else ""

        if slide_placeholders:
            issues.append(f"Slide {idx}: placeholder text detected ({slide_placeholders[0]})")
        if word_count > 160:
            issues.append(f"Slide {idx}: high text density ({word_count} words; consider splitting)")

        slides_report.append(
            {
                "slide_index": idx,
                "first_text": first_line[:120],
                "word_count": word_count,
                "shape_count": len(slide.shapes),
                "charts": n_charts,
                "tables": n_tables,
                "images": n_images,
                "has_notes": has_notes,
                "placeholder_hits": slide_placeholders,
            }
        )

    return {
        "file": str(pptx_path),
        "slide_count": len(prs.slides),
        "dimensions_in": {"width": w_in, "height": h_in, "is_16x9": abs((w_in / max(0.1, h_in)) - (16.0 / 9.0)) < 0.05},
        "fonts_used": dict(fonts.most_common(12)),
        "total_words": sum(s["word_count"] for s in slides_report),
        "issues": issues,
        "slides": slides_report,
    }


def extract_pptx_style(pptx_path: Path, base_tokens_path: Path | None = None) -> dict[str, Any]:
    """Extract corporate theme colors and fonts from ppt/theme/theme1.xml into a style_tokens dict."""
    base_path = base_tokens_path or locate_default_tokens_file(Path(__file__))
    if base_path is None or not base_path.is_file():
        raise FileNotFoundError("Base style_tokens.json not found")
    tokens = json.loads(base_path.read_text(encoding="utf-8"))

    scheme_colors: dict[str, str] = {}
    major_font = ""
    minor_font = ""

    with zipfile.ZipFile(pptx_path, "r") as zf:
        theme_files = sorted(n for n in zf.namelist() if n.startswith("ppt/theme/theme") and n.endswith(".xml"))
        if theme_files:
            root = ET.fromstring(zf.read(theme_files[0]))
            clr_scheme = root.find(".//a:clrScheme", DRAWING_NS)
            if clr_scheme is not None:
                for child in clr_scheme:
                    tag = child.tag.split("}")[-1]
                    srgb = child.find("a:srgbClr", DRAWING_NS)
                    sys_clr = child.find("a:sysClr", DRAWING_NS)
                    if srgb is not None and srgb.attrib.get("val"):
                        scheme_colors[tag] = normalize_hex(srgb.attrib["val"])
                    elif sys_clr is not None and sys_clr.attrib.get("lastClr"):
                        scheme_colors[tag] = normalize_hex(sys_clr.attrib["lastClr"])

            mj = root.find(".//a:majorFont/a:latin", DRAWING_NS)
            mn = root.find(".//a:minorFont/a:latin", DRAWING_NS)
            if mj is not None and mj.attrib.get("typeface"):
                major_font = mj.attrib["typeface"]
            if mn is not None and mn.attrib.get("typeface"):
                minor_font = mn.attrib["typeface"]

    # Map extracted scheme colors onto McDecksey's dark_anchor, focal_accent, secondary_accent
    dark_anchor = scheme_colors.get("dk2") or scheme_colors.get("dk1") or "#051C2C"
    if relative_luminance(dark_anchor) > 0.25:
        dark_anchor = blend_hex(dark_anchor, "#0A0F18", 0.60)
    focal_accent = scheme_colors.get("accent1") or "#2251FF"
    secondary_accent = scheme_colors.get("accent2") or scheme_colors.get("accent3") or "#00A9F4"

    tokens.setdefault("meta", {})["extractor"] = f"inspect_deck.py extract-style ({pptx_path.name})"
    tokens["colors"]["backgrounds"]["canvas_dark"] = dark_anchor
    tokens["colors"]["text"]["primary"] = dark_anchor
    tokens["colors"]["accents"]["deep_navy"] = dark_anchor
    tokens["colors"]["accents"]["primary"] = focal_accent
    tokens["colors"]["accents"]["electric_blue"] = focal_accent
    tokens["colors"]["accents"]["cyan"] = secondary_accent
    tokens["colors"]["backgrounds"]["callout_bg"] = blend_hex(focal_accent, "#FFFFFF", 0.90)
    tokens["color_presets"] = build_color_presets_catalog(dark_anchor, focal_accent, secondary_accent)

    if major_font or minor_font:
        tokens["typography"]["font_stacks"]["extracted_template"] = {
            "display_serif": major_font or "Georgia",
            "body_sans": minor_font or "Arial",
            "mono": "Consolas",
        }

    return tokens


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit an existing .pptx or extract corporate theme tokens.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Inspect an existing .pptx and emit a JSON diagnostic report")
    p_audit.add_argument("--input", required=True, help="Path to existing .pptx file")
    p_audit.add_argument("--output", default=None, help="Optional output JSON path (prints to stdout if omitted)")

    p_style = sub.add_parser("extract-style", help="Extract theme colors and fonts from a .pptx into style_tokens.json")
    p_style.add_argument("--input", required=True, help="Path to corporate template .pptx")
    p_style.add_argument("--output", required=True, help="Output style_tokens JSON path")
    p_style.add_argument("--base-tokens", default=None, help="Optional base style_tokens.json path")

    args = parser.parse_args(argv)
    inp = Path(args.input)
    if not inp.is_file():
        print(f"ERROR: input file not found: {inp}", file=sys.stderr)
        return 2

    if args.command == "audit":
        report = audit_pptx(inp)
        text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            out = Path(args.output)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            print(f"Wrote audit report ({report['slide_count']} slides, {len(report['issues'])} issues) -> {out}")
        else:
            print(text)
        return 0

    if args.command == "extract-style":
        base_p = Path(args.base_tokens) if args.base_tokens else None
        tokens = extract_pptx_style(inp, base_tokens_path=base_p)
        out = Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(tokens, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"Extracted PPTX theme tokens (dark={tokens['colors']['backgrounds']['canvas_dark']}, "
            f"focal={tokens['colors']['accents']['primary']}, secondary={tokens['colors']['accents']['cyan']}) -> {out}"
        )
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
