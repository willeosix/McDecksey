#!/usr/bin/env python3
"""Extract corporate slide design-system tokens from a PDF or directory of PDFs.

Combines pypdf (page box geometry, font resources, content-stream color operators)
and pdfplumber (character bounding boxes, font styles, vector rects/lines/curves,
stroke widths, margin percentiles, header/content/footer bands, and X-column
alignment clusters) to produce a schema-validated style_tokens JSON file normalized
to a 13.333" x 7.5" (960 x 540 pt) PowerPoint canvas and 720 x 405 pt Google Slides
canvas (0.75x scale).
"""

from __future__ import annotations

import argparse
import colorsys
import json
import logging
import math
import re
import statistics
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import jsonschema
import pdfplumber
import pypdf
from pypdf.generic import ContentStream

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from mcdecksey.tokens import build_color_presets_catalog  # noqa: E402

# Silence verbose parser warnings on older or non-conforming PDFs.
for _logger_name in ("pypdf", "pdfminer", "pdfplumber"):
    logging.getLogger(_logger_name).setLevel(logging.ERROR)

TARGET_W_PT = 960.0
TARGET_H_PT = 540.0
TARGET_W_IN = 13.3333
TARGET_H_IN = 7.5
GSLIDES_SCALE = 0.75
EMU_PER_INCH = 914400

SUBSET_PREFIX_RE = re.compile(r"^[A-Z]{6}\+")
COLOR_OPERATORS = {"rg", "RG", "k", "K", "g", "G"}


def clamp(value: float, lo: float, hi: float) -> float:
    """Clamp a floating-point value to [lo, hi]."""
    return max(lo, min(hi, value))


def round4(value: float) -> float:
    return round(float(value), 4)


def round2(value: float) -> float:
    return round(float(value), 2)


def rgb_float_to_hex(r: float, g: float, b: float) -> str:
    ri = int(round(clamp(r, 0.0, 1.0) * 255))
    gi = int(round(clamp(g, 0.0, 1.0) * 255))
    bi = int(round(clamp(b, 0.0, 1.0) * 255))
    return f"#{ri:02X}{gi:02X}{bi:02X}"


def cmyk_to_hex(c: float, m: float, y: float, k: float) -> str:
    c, m, y, k = (clamp(v, 0.0, 1.0) for v in (c, m, y, k))
    r = (1.0 - c) * (1.0 - k)
    g = (1.0 - m) * (1.0 - k)
    b = (1.0 - y) * (1.0 - k)
    return rgb_float_to_hex(r, g, b)


def color_to_hex(color: Any) -> str | None:
    """Normalize a pdfplumber or PDF color tuple/scalar to #RRGGBB."""
    if color is None:
        return None
    if isinstance(color, (int, float)):
        v = float(color)
        if v > 1.0:
            v = v / 255.0
        return rgb_float_to_hex(v, v, v)
    if isinstance(color, (list, tuple)):
        nums: list[float] = []
        for item in color:
            try:
                nums.append(float(item))
            except (TypeError, ValueError):
                return None
        if len(nums) == 1:
            v = nums[0] / 255.0 if nums[0] > 1.0 else nums[0]
            return rgb_float_to_hex(v, v, v)
        if len(nums) == 3:
            if any(v > 1.0 for v in nums):
                nums = [v / 255.0 for v in nums]
            return rgb_float_to_hex(nums[0], nums[1], nums[2])
        if len(nums) == 4:
            if any(v > 1.0 for v in nums):
                nums = [v / 255.0 for v in nums]
            return cmyk_to_hex(nums[0], nums[1], nums[2], nums[3])
    return None


def hex_to_rgb_unit(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return (
        int(h[0:2], 16) / 255.0,
        int(h[2:4], 16) / 255.0,
        int(h[4:6], 16) / 255.0,
    )


def hex_luminance(hex_color: str) -> float:
    r, g, b = hex_to_rgb_unit(hex_color)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def hex_hsv(hex_color: str) -> tuple[float, float, float]:
    r, g, b = hex_to_rgb_unit(hex_color)
    return colorsys.rgb_to_hsv(r, g, b)


def strip_subset_prefix(font_name: str) -> str:
    cleaned = font_name.lstrip("/").strip()
    return SUBSET_PREFIX_RE.sub("", cleaned)


def font_family_base(font_name: str) -> str:
    cleaned = strip_subset_prefix(font_name)
    for sep in ("-", ",", "_"):
        if sep in cleaned:
            cleaned = cleaned.split(sep, 1)[0]
    if cleaned.endswith("MT") and len(cleaned) > 3:
        cleaned = cleaned[:-2]
    return cleaned.strip() or "Unknown"


def classify_aspect(width_pt: float, height_pt: float) -> str:
    if height_pt <= 0 or width_pt <= 0:
        return "unknown"
    ratio = width_pt / height_pt
    if ratio < 1.0:
        return "portrait_report"
    if 1.65 <= ratio <= 1.90:
        return "16:9"
    return "landscape_other"


def select_page_indices(total_pages: int, max_pages: int) -> list[int]:
    """Select deterministic representative page indices up to max_pages."""
    if total_pages <= 0:
        return []
    if max_pages <= 0 or total_pages <= max_pages:
        return list(range(total_pages))
    if max_pages == 1:
        return [0]
    # Keep first 3 pages (covers/exec summary/dividers) and evenly sample the rest.
    head_count = min(3, max_pages)
    indices = list(range(head_count))
    remaining_slots = max_pages - head_count
    if remaining_slots > 0:
        span_start = head_count
        span_end = total_pages - 1
        if remaining_slots == 1:
            indices.append(span_end)
        else:
            step = (span_end - span_start) / float(remaining_slots - 1)
            for i in range(remaining_slots):
                idx = int(round(span_start + i * step))
                if idx not in indices and 0 <= idx < total_pages:
                    indices.append(idx)
    return sorted(indices)


def extract_pypdf_page_colors(page: pypdf.PageObject, reader: pypdf.PdfReader) -> tuple[Counter[str], Counter[str]]:
    """Extract fill and stroke colors from pypdf content-stream operators."""
    fills: Counter[str] = Counter()
    strokes: Counter[str] = Counter()
    try:
        content = ContentStream(page.get_contents(), reader)
    except Exception:
        return fills, strokes

    try:
        for operands, operator in content.operations:
            op = operator.decode("latin-1") if isinstance(operator, bytes) else str(operator)
            if op not in COLOR_OPERATORS:
                continue
            try:
                vals = [float(x) for x in operands]
            except (TypeError, ValueError):
                continue
            hex_val: str | None = None
            if op in ("rg", "RG") and len(vals) == 3:
                hex_val = rgb_float_to_hex(vals[0], vals[1], vals[2])
            elif op in ("k", "K") and len(vals) == 4:
                hex_val = cmyk_to_hex(vals[0], vals[1], vals[2], vals[3])
            elif op in ("g", "G") and len(vals) == 1:
                hex_val = rgb_float_to_hex(vals[0], vals[0], vals[0])
            if hex_val:
                if op.islower():
                    fills[hex_val] += 1
                else:
                    strokes[hex_val] += 1
    except Exception:
        pass
    return fills, strokes


def extract_pypdf_fonts(page: pypdf.PageObject) -> list[str]:
    """Inspect /Resources -> /Font -> /BaseFont using pypdf."""
    found: list[str] = []
    try:
        resources = page.get("/Resources")
        if resources is None:
            return found
        resources = resources.get_object()
        fonts = resources.get("/Font")
        if fonts is None:
            return found
        fonts = fonts.get_object()
        for font_ref in fonts.values():
            try:
                font_obj = font_ref.get_object()
                base_font = font_obj.get("/BaseFont")
                if base_font:
                    found.append(strip_subset_prefix(str(base_font)))
            except Exception:
                continue
    except Exception:
        pass
    return found


def group_chars_to_lines(
    chars: list[dict[str, Any]],
    page_w: float,
    page_h: float,
) -> list[dict[str, Any]]:
    """Group pdfplumber chars into visual text lines with normalized coordinates."""
    buckets: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for ch in chars:
        text = ch.get("text", "")
        if not text or not text.strip():
            continue
        top = float(ch.get("top", 0.0))
        y_key = int(round(top / 3.0))
        buckets[y_key].append(ch)

    lines: list[dict[str, Any]] = []
    scale_y = TARGET_H_PT / page_h if page_h > 0 else 1.0
    for bucket in buckets.values():
        bucket.sort(key=lambda c: float(c.get("x0", 0.0)))
        text_str = "".join(str(c.get("text", "")) for c in bucket).strip()
        if not text_str:
            continue
        x0 = min(float(c.get("x0", 0.0)) for c in bucket)
        x1 = max(float(c.get("x1", 0.0)) for c in bucket)
        top = min(float(c.get("top", 0.0)) for c in bucket)
        bottom = max(float(c.get("bottom", 0.0)) for c in bucket)
        sizes = [float(c.get("size", 0.0)) for c in bucket if float(c.get("size", 0.0)) > 0]
        if not sizes:
            continue
        med_size_norm = statistics.median(sizes) * scale_y
        font_counts = Counter(strip_subset_prefix(str(c.get("fontname", ""))) for c in bucket)
        dominant_font = font_counts.most_common(1)[0][0] if font_counts else ""
        color_counts = Counter(
            hx
            for c in bucket
            if (hx := color_to_hex(c.get("non_stroking_color"))) is not None
        )
        dominant_color = color_counts.most_common(1)[0][0] if color_counts else None
        lines.append(
            {
                "text": text_str,
                "x0_ratio": clamp(x0 / page_w, 0.0, 1.0),
                "x1_ratio": clamp(x1 / page_w, 0.0, 1.0),
                "top_ratio": clamp(top / page_h, 0.0, 1.0),
                "bottom_ratio": clamp(bottom / page_h, 0.0, 1.0),
                "size_pt_norm": med_size_norm,
                "font": dominant_font,
                "color": dominant_color,
                "char_count": len(bucket),
            }
        )
    return lines


def analyze_single_pdf(pdf_path_str: str, max_pages: int) -> dict[str, Any]:
    """Extract raw geometry, color, typography, and stroke statistics from one PDF."""
    pdf_path = Path(pdf_path_str)
    result: dict[str, Any] = {
        "file": pdf_path.name,
        "failed": False,
        "error": None,
        "total_pages": 0,
        "pages_scanned": 0,
        "landscape_pages": 0,
        "portrait_pages": 0,
        "widescreen_16x9_pages": 0,
        "other_landscape_pages": 0,
        "page_sizes": Counter(),
        "pypdf_fonts": Counter(),
        "pypdf_fill_colors": Counter(),
        "pypdf_stroke_colors": Counter(),
        "bg_colors": Counter(),
        "text_colors": Counter(),
        "vector_fill_colors": Counter(),
        "vector_stroke_colors": Counter(),
        "font_char_counts": Counter(),
        "font_page_counts": Counter(),
        "font_sizes_by_font": defaultdict(list),
        "zone_sizes": defaultdict(list),
        "margins_left": [],
        "margins_right": [],
        "margins_top": [],
        "margins_bottom": [],
        "header_divider_ys": [],
        "footer_top_ys": [],
        "content_top_ys": [],
        "x_cluster_bins": Counter(),
        "linewidths_norm": Counter(),
    }

    try:
        reader = pypdf.PdfReader(str(pdf_path))
        total_pages = len(reader.pages)
        result["total_pages"] = total_pages
    except Exception as exc:
        result["failed"] = True
        result["error"] = f"pypdf open failed: {exc}"
        return result

    sampled_indices = select_page_indices(total_pages, max_pages)
    landscape_indices: list[tuple[int, float, float]] = []

    for idx in sampled_indices:
        try:
            page = reader.pages[idx]
            box = page.cropbox if page.cropbox is not None else page.mediabox
            w_pt = abs(float(box.width))
            h_pt = abs(float(box.height))
            rotation = int(page.get("/Rotate", 0) or 0) % 360
            if rotation in (90, 270):
                w_pt, h_pt = h_pt, w_pt
            aspect = classify_aspect(w_pt, h_pt)
            size_key = f"{round(w_pt, 1)}x{round(h_pt, 1)}|{aspect}"
            result["page_sizes"][size_key] += 1
            result["pages_scanned"] += 1

            if aspect == "portrait_report":
                result["portrait_pages"] += 1
            else:
                result["landscape_pages"] += 1
                if aspect == "16:9":
                    result["widescreen_16x9_pages"] += 1
                else:
                    result["other_landscape_pages"] += 1
                landscape_indices.append((idx, w_pt, h_pt))

            for fname in extract_pypdf_fonts(page):
                result["pypdf_fonts"][fname] += 1

            p_fills, p_strokes = extract_pypdf_page_colors(page, reader)
            result["pypdf_fill_colors"].update(p_fills)
            result["pypdf_stroke_colors"].update(p_strokes)
        except Exception:
            continue

    # Run pdfplumber detailed inspection on sampled landscape pages
    # (or sampled pages if the input PDF contains only portrait pages).
    plumber_targets = [idx for idx, _, _ in landscape_indices]
    is_landscape_pass = True
    if not plumber_targets and sampled_indices:
        plumber_targets = sampled_indices[: min(5, len(sampled_indices))]
        is_landscape_pass = False

    if not plumber_targets:
        return _serialize_counters(result)

    try:
        with pdfplumber.open(str(pdf_path)) as pdf:
            for idx in plumber_targets:
                if idx >= len(pdf.pages):
                    continue
                page = pdf.pages[idx]
                try:
                    w_pt = float(page.width)
                    h_pt = float(page.height)
                    if w_pt <= 0 or h_pt <= 0:
                        continue
                    scale_y = TARGET_H_PT / h_pt
                    page_area = w_pt * h_pt

                    # 1. Inspect characters & text lines
                    chars = page.chars or []
                    page_fonts_seen: set[str] = set()
                    for ch in chars:
                        txt = ch.get("text", "")
                        if not txt or not txt.strip():
                            continue
                        fname = strip_subset_prefix(str(ch.get("fontname", "")))
                        if fname:
                            result["font_char_counts"][fname] += 1
                            page_fonts_seen.add(fname)
                            sz = float(ch.get("size", 0.0)) * scale_y
                            if 4.0 <= sz <= 96.0 and len(result["font_sizes_by_font"][fname]) < 400:
                                result["font_sizes_by_font"][fname].append(round(sz, 1))
                        hx = color_to_hex(ch.get("non_stroking_color"))
                        if hx:
                            result["text_colors"][hx] += 1
                    for fname in page_fonts_seen:
                        result["font_page_counts"][fname] += 1

                    lines = group_chars_to_lines(chars, w_pt, h_pt)
                    if is_landscape_pass and lines:
                        valid_x0 = [ln["x0_ratio"] for ln in lines if ln["x0_ratio"] > 0.015]
                        valid_x1 = [ln["x1_ratio"] for ln in lines if ln["x1_ratio"] < 0.985]
                        valid_top = [ln["top_ratio"] for ln in lines if ln["top_ratio"] > 0.01]
                        valid_bot = [ln["bottom_ratio"] for ln in lines if ln["bottom_ratio"] < 0.99]

                        if valid_x0:
                            result["margins_left"].append(min(valid_x0))
                        if valid_x1:
                            result["margins_right"].append(1.0 - max(valid_x1))
                        if valid_top:
                            result["margins_top"].append(min(valid_top))
                        if valid_bot:
                            result["margins_bottom"].append(1.0 - max(valid_bot))

                        for ln in lines:
                            top_r = ln["top_ratio"]
                            sz = ln["size_pt_norm"]
                            text_s = ln["text"]
                            if not (4.0 <= sz <= 84.0):
                                continue

                            # Classify vertical zones & typography roles
                            if idx == 0 and sz >= 24.0:
                                result["zone_sizes"]["cover_title"].append(sz)
                            elif idx == 0 and 12.0 <= sz < 24.0:
                                result["zone_sizes"]["cover_subtitle"].append(sz)
                            elif top_r < 0.06 and sz <= 12.0 and text_s.isupper():
                                result["zone_sizes"]["eyebrow_kicker"].append(sz)
                            elif top_r < 0.18 and sz >= 16.0:
                                result["zone_sizes"]["action_title"].append(sz)
                            elif 0.10 <= top_r < 0.24 and 11.5 <= sz < 16.5:
                                result["zone_sizes"]["subtitle_lead"].append(sz)
                            elif top_r >= 0.90:
                                if text_s.isdigit() and ln["x0_ratio"] > 0.80:
                                    result["zone_sizes"]["slide_number"].append(sz)
                                else:
                                    result["zone_sizes"]["footnote_source"].append(sz)
                                    result["footer_top_ys"].append(top_r)
                            elif 0.18 <= top_r < 0.88:
                                result["content_top_ys"].append(top_r)
                                # X-alignment clustering in 0.5% bins
                                x_bin = round(ln["x0_ratio"] * 200) / 200.0
                                result["x_cluster_bins"][f"{x_bin:.3f}"] += 1

                                if sz >= 28.0 and any(c.isdigit() for c in text_s):
                                    result["zone_sizes"]["kpi_hero_number"].append(sz)
                                elif 12.5 <= sz <= 17.5 and "bold" in ln["font"].lower():
                                    result["zone_sizes"]["section_header"].append(sz)
                                elif 9.5 <= sz <= 13.0:
                                    result["zone_sizes"]["body_primary"].append(sz)
                                elif 7.5 <= sz < 9.5:
                                    result["zone_sizes"]["chart_axis_label"].append(sz)

                    # 2. Inspect vector rectangles, lines, and curves
                    rects = page.rects or []
                    if len(rects) > 1500:
                        step = max(1, len(rects) // 1500)
                        rects = rects[::step]

                    for rect in rects:
                        rw = abs(float(rect.get("width", 0.0)))
                        rh = abs(float(rect.get("height", 0.0)))
                        r_area = rw * rh
                        fill_hex = color_to_hex(rect.get("non_stroking_color"))
                        stroke_hex = color_to_hex(rect.get("stroking_color"))
                        lw = rect.get("linewidth")

                        if fill_hex:
                            if r_area >= 0.75 * page_area:
                                result["bg_colors"][fill_hex] += 1
                            elif is_landscape_pass and rh <= 2.5 and rw >= 0.55 * w_pt:
                                # Thin filled horizontal divider bar
                                y_ratio = clamp(float(rect.get("top", 0.0)) / h_pt, 0.0, 1.0)
                                if 0.08 <= y_ratio <= 0.25:
                                    result["header_divider_ys"].append(y_ratio)
                                result["vector_stroke_colors"][fill_hex] += 1
                            else:
                                result["vector_fill_colors"][fill_hex] += 1

                        if stroke_hex and lw is not None and float(lw) > 0:
                            result["vector_stroke_colors"][stroke_hex] += 1
                            lw_norm = round(float(lw) * scale_y, 2)
                            if 0.1 <= lw_norm <= 8.0:
                                result["linewidths_norm"][f"{lw_norm:.2f}"] += 1

                    v_lines = page.lines or []
                    if len(v_lines) > 1500:
                        step = max(1, len(v_lines) // 1500)
                        v_lines = v_lines[::step]

                    for ln_obj in v_lines:
                        stroke_hex = color_to_hex(ln_obj.get("stroking_color"))
                        lw = ln_obj.get("linewidth")
                        if stroke_hex:
                            result["vector_stroke_colors"][stroke_hex] += 1
                        if lw is not None and float(lw) > 0:
                            lw_norm = round(float(lw) * scale_y, 2)
                            if 0.1 <= lw_norm <= 8.0:
                                result["linewidths_norm"][f"{lw_norm:.2f}"] += 1
                        if is_landscape_pass:
                            l_w = abs(float(ln_obj.get("x1", 0.0)) - float(ln_obj.get("x0", 0.0)))
                            l_h = abs(float(ln_obj.get("bottom", 0.0)) - float(ln_obj.get("top", 0.0)))
                            if l_h <= 2.0 and l_w >= 0.55 * w_pt:
                                y_ratio = clamp(float(ln_obj.get("top", 0.0)) / h_pt, 0.0, 1.0)
                                if 0.08 <= y_ratio <= 0.25:
                                    result["header_divider_ys"].append(y_ratio)

                    curves = page.curves or []
                    if len(curves) > 1000:
                        step = max(1, len(curves) // 1000)
                        curves = curves[::step]

                    for cv in curves:
                        fill_hex = color_to_hex(cv.get("non_stroking_color"))
                        stroke_hex = color_to_hex(cv.get("stroking_color"))
                        lw = cv.get("linewidth")
                        if fill_hex:
                            result["vector_fill_colors"][fill_hex] += 1
                        if stroke_hex:
                            result["vector_stroke_colors"][stroke_hex] += 1
                        if lw is not None and float(lw) > 0:
                            lw_norm = round(float(lw) * scale_y, 2)
                            if 0.1 <= lw_norm <= 8.0:
                                result["linewidths_norm"][f"{lw_norm:.2f}"] += 1
                finally:
                    page.flush_cache()
    except Exception as exc:
        if result["pages_scanned"] == 0:
            result["failed"] = True
            result["error"] = f"pdfplumber failed: {exc}"

    return _serialize_counters(result)


def _serialize_counters(data: dict[str, Any]) -> dict[str, Any]:
    """Convert Counter and defaultdict instances into plain dicts for multiprocessing."""
    out = dict(data)
    for key in (
        "page_sizes",
        "pypdf_fonts",
        "pypdf_fill_colors",
        "pypdf_stroke_colors",
        "bg_colors",
        "text_colors",
        "vector_fill_colors",
        "vector_stroke_colors",
        "font_char_counts",
        "font_page_counts",
        "x_cluster_bins",
        "linewidths_norm",
    ):
        out[key] = dict(data[key])
    out["font_sizes_by_font"] = {k: list(v) for k, v in data["font_sizes_by_font"].items()}
    out["zone_sizes"] = {k: list(v) for k, v in data["zone_sizes"].items()}
    return out


def percentile(values: list[float], p: float, default: float) -> float:
    if not values:
        return default
    sorted_vals = sorted(values)
    k = (len(sorted_vals) - 1) * clamp(p, 0.0, 1.0)
    f = math.floor(k)
    c = math.ceil(k)
    if f == c:
        return sorted_vals[int(k)]
    return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)


def top_color_entries(counter: Counter[str], limit: int = 12) -> list[dict[str, Any]]:
    total = sum(counter.values())
    if total == 0:
        return []
    entries = []
    for hx, cnt in counter.most_common(limit):
        entries.append(
            {
                "hex": hx,
                "count": int(cnt),
                "share_pct": round2(100.0 * cnt / total),
            }
        )
    return entries


def pick_color_matching(
    counter: Counter[str],
    predicate: Any,
    fallback: str,
    min_count: int = 3,
) -> str:
    for hx, cnt in counter.most_common(40):
        if cnt < min_count:
            break
        if predicate(hx):
            return hx
    return fallback


def build_column_preset(
    col_spans: list[int],
    margin_left_in: float,
    margin_right_in: float,
    gutter_in: float,
) -> dict[str, Any]:
    usable_w = TARGET_W_IN - margin_left_in - margin_right_in
    col_unit = (usable_w - 11.0 * gutter_in) / 12.0
    cols = []
    cursor_col = 0
    for span in col_spans:
        x_in = margin_left_in + cursor_col * (col_unit + gutter_in)
        w_in = span * col_unit + (span - 1) * gutter_in
        cols.append(
            {
                "x_in": round4(x_in),
                "width_in": round4(w_in),
                "x_ratio": round4(x_in / TARGET_W_IN),
                "width_ratio": round4(w_in / TARGET_W_IN),
                "span_cols": span,
            }
        )
        cursor_col += span
    return {"col_spans": col_spans, "columns": cols}


def make_dim(ratio: float, axis_in: float, axis_pt: float) -> dict[str, float]:
    val_in = ratio * axis_in
    val_pt = ratio * axis_pt
    return {
        "ratio": round4(ratio),
        "in": round4(val_in),
        "pt": round2(val_pt),
        "pt_gslides": round2(val_pt * GSLIDES_SCALE),
    }


def make_type_style(
    role_family: str,
    size_pt: float,
    weight: str,
    italic: bool,
    line_height: float,
    color_ref: str,
    **extra: Any,
) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "role_family": role_family,
        "size_pt": round2(size_pt),
        "size_pt_gslides": round2(size_pt * GSLIDES_SCALE),
        "weight": weight,
        "italic": italic,
        "line_height": round2(line_height),
        "color_ref": color_ref,
    }
    entry.update(extra)
    return entry


def synthesize_tokens(
    per_pdf_results: list[dict[str, Any]],
    input_path: Path,
) -> dict[str, Any]:
    """Aggregate extracted metrics into a complete schema-compliant style_tokens dict."""
    pdfs_scanned = len(per_pdf_results)
    pdfs_failed = sum(1 for r in per_pdf_results if r["failed"])
    total_pages_in_corpus = sum(r["total_pages"] for r in per_pdf_results)
    pages_scanned = sum(r["pages_scanned"] for r in per_pdf_results)
    landscape_pages = sum(r["landscape_pages"] for r in per_pdf_results)
    portrait_pages = sum(r["portrait_pages"] for r in per_pdf_results)
    widescreen_pages = sum(r["widescreen_16x9_pages"] for r in per_pdf_results)
    other_landscape_pages = sum(r["other_landscape_pages"] for r in per_pdf_results)

    page_sizes: Counter[str] = Counter()
    pypdf_fonts: Counter[str] = Counter()
    pypdf_fills: Counter[str] = Counter()
    pypdf_strokes: Counter[str] = Counter()
    bg_colors: Counter[str] = Counter()
    text_colors: Counter[str] = Counter()
    vector_fills: Counter[str] = Counter()
    vector_strokes: Counter[str] = Counter()
    font_char_counts: Counter[str] = Counter()
    font_page_counts: Counter[str] = Counter()
    font_sizes_by_font: dict[str, list[float]] = defaultdict(list)
    zone_sizes: dict[str, list[float]] = defaultdict(list)

    margins_left: list[float] = []
    margins_right: list[float] = []
    margins_top: list[float] = []
    margins_bottom: list[float] = []
    header_divider_ys: list[float] = []
    footer_top_ys: list[float] = []
    content_top_ys: list[float] = []
    x_cluster_bins: Counter[str] = Counter()
    linewidths_norm: Counter[str] = Counter()

    for r in per_pdf_results:
        page_sizes.update(r["page_sizes"])
        pypdf_fonts.update(r["pypdf_fonts"])
        pypdf_fills.update(r["pypdf_fill_colors"])
        pypdf_strokes.update(r["pypdf_stroke_colors"])
        bg_colors.update(r["bg_colors"])
        text_colors.update(r["text_colors"])
        vector_fills.update(r["vector_fill_colors"])
        vector_strokes.update(r["vector_stroke_colors"])
        font_char_counts.update(r["font_char_counts"])
        font_page_counts.update(r["font_page_counts"])
        for fn, szs in r["font_sizes_by_font"].items():
            if len(font_sizes_by_font[fn]) < 2000:
                font_sizes_by_font[fn].extend(szs)
        for zk, szs in r["zone_sizes"].items():
            zone_sizes[zk].extend(szs)
        margins_left.extend(r["margins_left"])
        margins_right.extend(r["margins_right"])
        margins_top.extend(r["margins_top"])
        margins_bottom.extend(r["margins_bottom"])
        header_divider_ys.extend(r["header_divider_ys"])
        footer_top_ys.extend(r["footer_top_ys"])
        content_top_ys.extend(r["content_top_ys"])
        x_cluster_bins.update(r["x_cluster_bins"])
        linewidths_norm.update(r["linewidths_norm"])

    # Combine pdfplumber vector fills with pypdf fill operators for richer color detection.
    combined_fills = Counter(vector_fills)
    combined_fills.update(pypdf_fills)
    combined_strokes = Counter(vector_strokes)
    combined_strokes.update(pypdf_strokes)

    # Observed page sizes list
    observed_page_sizes: list[dict[str, Any]] = []
    for key, cnt in page_sizes.most_common(15):
        dim_part, aspect = key.split("|", 1)
        w_str, h_str = dim_part.split("x", 1)
        observed_page_sizes.append(
            {
                "width_pt": float(w_str),
                "height_pt": float(h_str),
                "aspect_class": aspect,
                "page_count": int(cnt),
            }
        )

    # Color role selection from corpus observations with canonical consulting fallbacks
    def is_near_white(hx: str) -> bool:
        return hex_luminance(hx) >= 0.96

    def is_light_tint(hx: str) -> bool:
        lum = hex_luminance(hx)
        _, sat, _ = hex_hsv(hx)
        return 0.86 <= lum < 0.98 and sat <= 0.12

    def is_dark_navy(hx: str) -> bool:
        h, s, v = hex_hsv(hx)
        lum = hex_luminance(hx)
        return 0.50 <= h <= 0.72 and s >= 0.35 and 0.02 <= lum <= 0.22

    def is_bright_blue(hx: str) -> bool:
        h, s, v = hex_hsv(hx)
        return 0.595 <= h <= 0.70 and s >= 0.60 and v >= 0.55

    def is_cyan(hx: str) -> bool:
        h, s, v = hex_hsv(hx)
        return 0.48 <= h < 0.595 and s >= 0.50 and v >= 0.60

    def is_dark_text(hx: str) -> bool:
        return hex_luminance(hx) <= 0.20

    def is_mid_gray_text(hx: str) -> bool:
        lum = hex_luminance(hx)
        _, sat, _ = hex_hsv(hx)
        return 0.25 <= lum <= 0.55 and sat <= 0.15

    def is_light_rule_gray(hx: str) -> bool:
        lum = hex_luminance(hx)
        _, sat, _ = hex_hsv(hx)
        return 0.68 <= lum <= 0.90 and sat <= 0.12

    canvas_light = pick_color_matching(bg_colors, is_near_white, "#FFFFFF", min_count=1)
    canvas_dark = pick_color_matching(bg_colors, is_dark_navy, "#051C2C", min_count=2)
    if canvas_dark == "#051C2C":
        canvas_dark = pick_color_matching(combined_fills, is_dark_navy, "#051C2C", min_count=10)
    canvas_tinted = pick_color_matching(combined_fills, is_light_tint, "#F5F7FA", min_count=5)
    bright_blue = pick_color_matching(combined_fills, is_bright_blue, "#2251FF", min_count=5)
    cyan_accent = pick_color_matching(combined_fills, is_cyan, "#00A9F4", min_count=5)
    if cyan_accent == bright_blue:
        cyan_accent = "#00A9F4" if bright_blue != "#00A9F4" else "#2251FF"
    text_primary = pick_color_matching(text_colors, is_dark_text, "#051C2C", min_count=5)
    text_secondary = pick_color_matching(text_colors, is_mid_gray_text, "#4A5568", min_count=5)
    rule_gray = pick_color_matching(combined_strokes, is_light_rule_gray, "#D0D7DE", min_count=5)

    # Typography sizes derived from corpus zone medians (clamped to readable bounds)
    def zone_median(key: str, default_pt: float, lo: float, hi: float) -> float:
        vals = zone_sizes.get(key, [])
        if len(vals) < 3:
            return default_pt
        return round2(clamp(statistics.median(vals), lo, hi))

    cover_title_pt = zone_median("cover_title", 36.0, 28.0, 44.0)
    cover_subtitle_pt = zone_median("cover_subtitle", 16.0, 13.0, 20.0)
    eyebrow_pt = zone_median("eyebrow_kicker", 9.0, 8.0, 11.0)
    action_title_pt = zone_median("action_title", 21.0, 18.0, 24.0)
    subtitle_lead_pt = zone_median("subtitle_lead", 13.0, 11.5, 15.0)
    section_header_pt = zone_median("section_header", 13.5, 12.0, 16.0)
    body_primary_pt = zone_median("body_primary", 11.0, 10.0, 12.5)
    body_secondary_pt = round2(max(9.5, body_primary_pt - 1.0))
    kpi_hero_pt = zone_median("kpi_hero_number", 38.0, 32.0, 44.0)
    chart_axis_pt = zone_median("chart_axis_label", 9.0, 8.0, 10.5)
    footnote_pt = zone_median("footnote_source", 8.0, 7.0, 9.0)
    slide_num_pt = zone_median("slide_number", 8.5, 7.5, 10.0)

    # Margins & vertical bands derived from landscape corpus percentiles (clamped cleanly)
    margin_left_ratio = clamp(percentile(margins_left, 0.25, 0.0413), 0.035, 0.060)
    margin_right_ratio = clamp(percentile(margins_right, 0.25, 0.0413), 0.035, 0.060)
    margin_top_ratio = clamp(percentile(margins_top, 0.25, 0.040), 0.032, 0.060)
    margin_bottom_ratio = clamp(percentile(margins_bottom, 0.25, 0.033), 0.025, 0.055)

    header_div_ratio = clamp(percentile(header_divider_ys, 0.50, 0.160), 0.135, 0.185)
    footer_y_ratio = clamp(percentile(footer_top_ys, 0.25, 0.925), 0.900, 0.950)
    content_start_ratio = round4(header_div_ratio + 0.022)
    content_end_ratio = round4(footer_y_ratio - 0.020)

    margin_left_in = margin_left_ratio * TARGET_W_IN
    margin_right_in = margin_right_ratio * TARGET_W_IN
    gutter_ratio = 0.015  # ~0.20 in on 13.333"
    gutter_in = gutter_ratio * TARGET_W_IN
    row_gutter_ratio = 0.024  # ~0.18 in on 7.5"

    # Observed X-column alignment clusters
    observed_x_clusters = [
        {
            "x_ratio": float(k),
            "x_in": round4(float(k) * TARGET_W_IN),
            "count": int(cnt),
        }
        for k, cnt in x_cluster_bins.most_common(16)
    ]

    # Observed stroke linewidths
    extracted_linewidths = [
        {"width_pt": float(k), "count": int(cnt)}
        for k, cnt in linewidths_norm.most_common(12)
    ]
    # Pick crisp rule weight from observed strokes if present
    header_rule_pt = 0.75
    if linewidths_norm:
        thin_candidates = [
            (float(k), cnt) for k, cnt in linewidths_norm.items() if 0.45 <= float(k) <= 1.25
        ]
        if thin_candidates:
            thin_candidates.sort(key=lambda x: x[1], reverse=True)
            header_rule_pt = round2(clamp(thin_candidates[0][0], 0.5, 1.0))

    # Extracted fonts summary
    extracted_fonts_list: list[dict[str, Any]] = []
    for fname, ch_cnt in font_char_counts.most_common(25):
        szs = font_sizes_by_font.get(fname, [])
        entry: dict[str, Any] = {
            "font_name": fname,
            "family": font_family_base(fname),
            "char_count": int(ch_cnt),
            "page_count": int(font_page_counts.get(fname, 0)),
        }
        if szs:
            entry["median_size_pt"] = round2(statistics.median(szs))
        extracted_fonts_list.append(entry)

    # Also include pypdf-only fonts if pdfplumber found no chars (e.g. image-heavy PDFs)
    if not extracted_fonts_list:
        for fname, pg_cnt in pypdf_fonts.most_common(25):
            extracted_fonts_list.append(
                {
                    "font_name": fname,
                    "family": font_family_base(fname),
                    "char_count": 0,
                    "page_count": int(pg_cnt),
                }
            )

    tokens: dict[str, Any] = {
        "meta": {
            "system_name": "McDecksey Corporate Slide Design System",
            "brand_family": "Executive Strategy Consulting",
            "version": "1.1.0",
            "extracted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "extractor": "extract_tokens.py (pypdf + pdfplumber)",
            "source_input": str(input_path),
            "corpus_stats": {
                "pdfs_scanned": pdfs_scanned,
                "pdfs_failed": pdfs_failed,
                "total_pages_in_corpus": total_pages_in_corpus,
                "pages_scanned": pages_scanned,
                "landscape_pages": landscape_pages,
                "portrait_pages": portrait_pages,
                "widescreen_16x9_pages": widescreen_pages,
                "other_landscape_pages": other_landscape_pages,
            },
        },
        "canvas": {
            "default_theme": "modern_16x9",
            "widescreen_16x9": {
                "width_in": 13.3333,
                "height_in": 7.5,
                "width_pt": 960.0,
                "height_pt": 540.0,
                "width_emu": 12192000,
                "height_emu": 6858000,
                "aspect_ratio": "16:9",
            },
            "google_slides_16x9": {
                "width_in": 10.0,
                "height_in": 5.625,
                "width_pt": 720,
                "height_pt": 405,
                "width_emu": 9144000,
                "height_emu": 5143500,
                "scale_from_pptx_16x9": 0.75,
                "aspect_ratio": "16:9",
            },
            "observed_page_sizes_pt": observed_page_sizes,
        },
        "colors": {
            "backgrounds": {
                "canvas_light": canvas_light,
                "canvas_dark": canvas_dark,
                "canvas_tinted": canvas_tinted,
                "callout_bg": "#EEF3F8",
                "callout_dark_bg": "#0A2540",
                "card_bg": "#F7F9FB",
                "section_divider_bg": canvas_dark,
            },
            "text": {
                "primary": text_primary,
                "secondary": text_secondary,
                "muted": "#6B7785",
                "on_dark": "#FFFFFF",
                "on_dark_muted": "#CBD5E1",
                "accent": bright_blue,
                "footnote": "#64748B",
                "slide_number": "#64748B",
            },
            "accents": {
                "primary": bright_blue,
                "deep_navy": canvas_dark,
                "bright_blue": bright_blue,
                "cyan": cyan_accent,
                "teal": "#008080",
                "positive": "#0D7A5F",
                "negative": "#C62828",
                "warning": "#D97706",
                "neutral_dark": "#334155",
                "neutral_mid": "#94A3B8",
                "neutral_light": "#E2E8F0",
            },
            "chart_palettes": {
                "sequential": [
                    canvas_dark,
                    "#0F3D6E",
                    bright_blue,
                    cyan_accent,
                    "#7CCDF7",
                    "#C5CED8",
                ],
                "categorical": [
                    canvas_dark,
                    bright_blue,
                    cyan_accent,
                    "#5B6B7C",
                    "#9AA7B5",
                    "#0D7A5F",
                ],
                "focal_vs_muted": {
                    "focal_primary": bright_blue,
                    "focal_secondary": canvas_dark,
                    "muted_primary": "#C5CED8",
                    "muted_secondary": "#9AA7B5",
                    "muted_light": "#E2E8F0",
                },
                "positive_negative_bridge": {
                    "start_total": canvas_dark,
                    "positive": bright_blue,
                    "negative": "#C62828",
                    "subtotal": "#3B556E",
                    "end_total": canvas_dark,
                    "connector": "#8A99A8",
                },
                "borders_and_rules": {
                    "header_rule": rule_gray,
                    "axis_line": "#64748B",
                    "gridline": "#E2E8F0",
                    "card_border": "#D0D7DE",
                    "table_header_rule": canvas_dark,
                    "table_row_rule": rule_gray,
                    "callout_border": bright_blue,
                    "connector_line": "#64748B",
                },
                "table_fills": {
                    "header_dark_bg": canvas_dark,
                    "header_light_bg": "#FFFFFF",
                    "row_even_bg": "#FFFFFF",
                    "row_odd_bg": "#F7F9FB",
                    "highlight_bg": "#EBF2FF",
                    "total_row_bg": "#EEF3F8",
                    "harvey_filled": canvas_dark,
                    "harvey_empty": "#FFFFFF",
                    "harvey_stroke": canvas_dark,
                },
            },
            "extracted_frequencies": {
                "page_backgrounds": top_color_entries(bg_colors, 12),
                "text_colors": top_color_entries(text_colors, 15),
                "vector_fills": top_color_entries(vector_fills, 20),
                "vector_strokes": top_color_entries(vector_strokes, 15),
                "pypdf_stream_fills": top_color_entries(pypdf_fills, 20),
                "pypdf_stream_strokes": top_color_entries(pypdf_strokes, 15),
            },
        },
        "color_presets": build_color_presets_catalog(canvas_dark, bright_blue, cyan_accent),
        "typography": {
            "font_stacks": {
                "universal_fallback": {
                    "display_serif": "Georgia",
                    "body_sans": "Arial",
                    "mono": "Consolas",
                },
                "brand_primary": {
                    "display_serif": "Bower",
                    "body_sans": "McKinsey Sans",
                    "mono": "Consolas",
                },
            },
            "hierarchy": {
                "cover_title": make_type_style(
                    "display_serif", cover_title_pt, "bold", False, 1.12, "text.on_dark",
                    max_lines=3, max_chars_per_line=44, align="left",
                ),
                "cover_subtitle": make_type_style(
                    "body_sans", cover_subtitle_pt, "regular", False, 1.30, "text.on_dark_muted",
                    max_lines=3, max_chars_per_line=70, align="left",
                ),
                "eyebrow_kicker": make_type_style(
                    "body_sans", eyebrow_pt, "bold", False, 1.10, "text.accent",
                    uppercase=True, letter_spacing_pt=0.8, max_lines=1, align="left",
                ),
                "action_title": make_type_style(
                    "display_serif", action_title_pt, "bold", False, 1.15, "text.primary",
                    max_lines=2, max_chars_per_line=86, align="left",
                ),
                "subtitle_lead": make_type_style(
                    "body_sans", subtitle_lead_pt, "regular", False, 1.25, "text.secondary",
                    max_lines=2, max_chars_per_line=110, align="left",
                ),
                "section_header": make_type_style(
                    "body_sans", section_header_pt, "bold", False, 1.20, "text.primary",
                    max_lines=2, align="left",
                ),
                "body_primary": make_type_style(
                    "body_sans", body_primary_pt, "regular", False, 1.28, "text.primary",
                    space_after_pt=4.0, align="left",
                ),
                "body_secondary": make_type_style(
                    "body_sans", body_secondary_pt, "regular", False, 1.25, "text.secondary",
                    space_after_pt=3.0, align="left",
                ),
                "kpi_hero_number": make_type_style(
                    "body_sans", kpi_hero_pt, "bold", False, 1.05, "text.primary",
                    max_lines=1, align="left",
                ),
                "kpi_label": make_type_style(
                    "body_sans", 10.5, "bold", False, 1.20, "text.secondary",
                    max_lines=2, align="left",
                ),
                "chart_title": make_type_style(
                    "body_sans", 12.0, "bold", False, 1.18, "text.primary",
                    max_lines=2, align="left",
                ),
                "chart_subtitle_unit": make_type_style(
                    "body_sans", 9.5, "regular", True, 1.15, "text.muted",
                    max_lines=1, align="left",
                ),
                "chart_axis_label": make_type_style(
                    "body_sans", chart_axis_pt, "regular", False, 1.10, "text.secondary",
                    align="center",
                ),
                "chart_data_label": make_type_style(
                    "body_sans", 9.5, "bold", False, 1.05, "text.primary",
                    align="center",
                ),
                "table_header": make_type_style(
                    "body_sans", 10.0, "bold", False, 1.15, "text.on_dark",
                    align="left",
                ),
                "table_cell": make_type_style(
                    "body_sans", 9.5, "regular", False, 1.20, "text.primary",
                    align="left",
                ),
                "diagram_node_title": make_type_style(
                    "body_sans", 10.5, "bold", False, 1.15, "text.primary",
                    max_lines=2, align="left",
                ),
                "diagram_node_body": make_type_style(
                    "body_sans", 9.5, "regular", False, 1.20, "text.secondary",
                    max_lines=4, align="left",
                ),
                "footnote_source": make_type_style(
                    "body_sans", footnote_pt, "regular", False, 1.15, "text.footnote",
                    max_lines=2, align="left",
                ),
                "slide_number": make_type_style(
                    "body_sans", slide_num_pt, "regular", False, 1.0, "text.slide_number",
                    max_lines=1, align="right",
                ),
            },
            "extracted_fonts": extracted_fonts_list,
        },
        "grid_and_margins": {
            "columns": 12,
            "margin_left": make_dim(margin_left_ratio, TARGET_W_IN, TARGET_W_PT),
            "margin_right": make_dim(margin_right_ratio, TARGET_W_IN, TARGET_W_PT),
            "margin_top": make_dim(margin_top_ratio, TARGET_H_IN, TARGET_H_PT),
            "margin_bottom": make_dim(margin_bottom_ratio, TARGET_H_IN, TARGET_H_PT),
            "header_zone": {
                "y_start_ratio": round4(margin_top_ratio),
                "y_end_ratio": round4(header_div_ratio),
                "y_start_in": round4(margin_top_ratio * TARGET_H_IN),
                "y_end_in": round4(header_div_ratio * TARGET_H_IN),
                "height_in": round4((header_div_ratio - margin_top_ratio) * TARGET_H_IN),
                "y_start_pt": round2(margin_top_ratio * TARGET_H_PT),
                "y_end_pt": round2(header_div_ratio * TARGET_H_PT),
                "divider_y_ratio": round4(header_div_ratio),
                "divider_y_in": round4(header_div_ratio * TARGET_H_IN),
            },
            "content_zone": {
                "y_start_ratio": content_start_ratio,
                "y_end_ratio": content_end_ratio,
                "y_start_in": round4(content_start_ratio * TARGET_H_IN),
                "y_end_in": round4(content_end_ratio * TARGET_H_IN),
                "height_in": round4((content_end_ratio - content_start_ratio) * TARGET_H_IN),
                "y_start_pt": round2(content_start_ratio * TARGET_H_PT),
                "y_end_pt": round2(content_end_ratio * TARGET_H_PT),
            },
            "footer_zone": {
                "y_start_ratio": round4(footer_y_ratio),
                "y_end_ratio": round4(1.0 - margin_bottom_ratio * 0.5),
                "y_start_in": round4(footer_y_ratio * TARGET_H_IN),
                "y_end_in": round4((1.0 - margin_bottom_ratio * 0.5) * TARGET_H_IN),
                "height_in": round4((1.0 - margin_bottom_ratio * 0.5 - footer_y_ratio) * TARGET_H_IN),
                "y_start_pt": round2(footer_y_ratio * TARGET_H_PT),
                "y_end_pt": round2((1.0 - margin_bottom_ratio * 0.5) * TARGET_H_PT),
            },
            "column_gutter": make_dim(gutter_ratio, TARGET_W_IN, TARGET_W_PT),
            "row_gutter": make_dim(row_gutter_ratio, TARGET_H_IN, TARGET_H_PT),
            "column_presets": {
                "1_col": build_column_preset([12], margin_left_in, margin_right_in, gutter_in),
                "2_col_equal": build_column_preset([6, 6], margin_left_in, margin_right_in, gutter_in),
                "2_col_35_65": build_column_preset([4, 8], margin_left_in, margin_right_in, gutter_in),
                "2_col_65_35": build_column_preset([8, 4], margin_left_in, margin_right_in, gutter_in),
                "3_col": build_column_preset([4, 4, 4], margin_left_in, margin_right_in, gutter_in),
                "4_col": build_column_preset([3, 3, 3, 3], margin_left_in, margin_right_in, gutter_in),
            },
            "observed_x_clusters_ratio": observed_x_clusters,
        },
        "strokes_and_rules": {
            "header_divider": {"width_pt": header_rule_pt, "color": rule_gray, "style": "solid"},
            "footer_divider": {"width_pt": 0.5, "color": "#E2E8F0", "style": "solid"},
            "axis_line": {"width_pt": 0.75, "color": "#64748B", "style": "solid"},
            "gridline": {"width_pt": 0.5, "color": "#E2E8F0", "style": "solid"},
            "table_header_border": {"width_pt": 1.5, "color": canvas_dark, "style": "solid"},
            "table_row_border": {"width_pt": 0.5, "color": rule_gray, "style": "solid"},
            "callout_border": {"width_pt": 1.0, "color": bright_blue, "style": "solid"},
            "connector_line": {"width_pt": 1.0, "color": "#64748B", "style": "solid"},
            "waterfall_connector": {"width_pt": 0.75, "color": "#8A99A8", "style": "dashed"},
            "accent_bar_thickness_pt": 3.0,
            "drop_shadow_allowed": False,
            "decorative_gradient_allowed": False,
            "extracted_linewidths_pt": extracted_linewidths,
        },
        "chart_rules": {
            "show_chart_border": False,
            "show_vertical_gridlines": False,
            "show_horizontal_gridlines": False,
            "show_value_axis_when_direct_labeled": False,
            "direct_data_labels": True,
            "legend_position": "top_left",
            "gap_width_pct": 85,
            "overlap_pct": -15,
            "line_stroke_pt": 2.25,
            "marker_size_pt": 6.0,
            "cagr_arrow": {
                "stroke_pt": 1.25,
                "color": canvas_dark,
                "badge_fill": "#FFFFFF",
                "badge_border": canvas_dark,
                "badge_text_color": canvas_dark,
                "badge_font_pt": 9.5,
                "badge_height_in": 0.30,
            },
            "waterfall": {
                "bar_gap_ratio": 0.32,
                "connector_style": "dashed",
                "connector_width_pt": 0.75,
                "connector_color": "#8A99A8",
                "zero_axis_width_pt": 1.0,
                "signed_labels": True,
            },
            "marimekko": {
                "column_gap_pt": 2.0,
                "min_segment_label_height_pt": 14.0,
                "border_width_pt": 0.75,
                "border_color": "#FFFFFF",
                "show_top_totals": True,
            },
            "scatter_quadrant": {
                "median_line_style": "dashed",
                "median_line_width_pt": 0.75,
                "median_line_color": "#94A3B8",
                "min_bubble_pt": 10.0,
                "max_bubble_pt": 36.0,
            },
            "supported_types": [
                "clustered_column",
                "stacked_column",
                "100_stacked_column",
                "horizontal_bar",
                "line",
                "donut",
                "waterfall",
                "marimekko",
                "scatter_quadrant",
            ],
        },
        "diagram_rules": {
            "process_chevrons": {
                "max_steps": 6,
                "chevron_tip_ratio": 0.14,
                "step_gap_in": 0.08,
                "header_height_in": 0.72,
                "enabler_bar_height_in": 0.55,
            },
            "issue_tree": {
                "max_depth": 4,
                "connector_style": "elbow",
                "connector_width_pt": 1.0,
                "connector_color": "#64748B",
                "column_gap_in": 0.35,
                "row_gap_in": 0.14,
                "node_border_width_pt": 0.75,
            },
            "matrix_2x2": {
                "axis_stroke_pt": 1.25,
                "axis_color": canvas_dark,
                "quadrant_gap_in": 0.14,
                "quadrant_padding_in": 0.16,
            },
            "layered_stack": {
                "layer_gap_in": 0.12,
                "layer_padding_in": 0.12,
                "capability_gap_in": 0.10,
                "governance_rail_width_in": 1.35,
            },
            "transformation_shift": {
                "left_col_ratio": 0.44,
                "arrow_col_ratio": 0.10,
                "right_col_ratio": 0.46,
                "row_gap_in": 0.14,
                "arrow_color": bright_blue,
            },
            "gantt_roadmap": {
                "label_col_ratio": 0.24,
                "header_height_in": 0.42,
                "row_height_in": 0.52,
                "bar_height_ratio": 0.56,
                "milestone_size_in": 0.18,
                "gridline_color": "#E2E8F0",
            },
        },
        "table_rules": {
            "vertical_borders": False,
            "horizontal_row_borders": True,
            "header_style": "dark_navy_fill",
            "header_fill": canvas_dark,
            "header_text_color": "#FFFFFF",
            "header_bottom_rule_pt": 1.5,
            "row_border_pt": 0.5,
            "row_border_color": rule_gray,
            "zebra_striping": True,
            "zebra_fill": "#F7F9FB",
            "cell_padding_x_in": 0.08,
            "cell_padding_y_in": 0.05,
            "numeric_alignment": "right",
            "text_alignment": "left",
            "harvey_balls": {
                "diameter_in": 0.22,
                "stroke_pt": 1.0,
                "fill_color": canvas_dark,
                "empty_color": "#FFFFFF",
                "stroke_color": canvas_dark,
                "supported_values": [0, 25, 50, 75, 100],
            },
        },
        "archetypes": {
            "cover_dark": {
                "description": "Deep navy executive cover with electric-blue vertical accent rule, serif display title, subtitle, and client/date footer.",
                "canvas_mode": "dark",
                "show_header_rule": False,
                "show_footer": False,
                "default_grid": "1_col",
            },
            "cover_light": {
                "description": "White executive cover with navy/blue left accent rule, dark navy serif display title, and clean metadata bar.",
                "canvas_mode": "light",
                "show_header_rule": False,
                "show_footer": False,
                "default_grid": "1_col",
            },
            "section_divider": {
                "description": "Navy/white split chapter divider featuring bold section numeral and highlighted deck agenda.",
                "canvas_mode": "split",
                "show_header_rule": False,
                "show_footer": False,
                "default_grid": "2_col_35_65",
            },
            "executive_summary": {
                "description": "Governing-thought synthesis banner over 3 to 4 numbered argument rows with quantified proof points.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "multi_column": {
                "description": "Flexible 2 to 5 column grid (equal or asymmetric 4+8 / 8+4) combining headers, bullets, callouts, charts, or tables.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "3_col",
            },
            "kpi_metric_callouts": {
                "description": "Hero KPI strip (36-44 pt figures with delta pills and captions) paired with an optional lower takeaway or chart band.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "4_col",
            },
            "chart_exhibit": {
                "description": "Primary analytical exhibit with Exhibit number, chart title, gray unit subtitle, chart canvas, and optional right/bottom insight panel.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_65_35",
            },
            "diagram_process_chevrons": {
                "description": "Sequential interlocking chevron pentagons over aligned phase activity columns and spanning bottom enabler bars.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_issue_tree": {
                "description": "Left-to-right MECE issue or driver tree (2-4 depth levels) with auto-laid-out boxes, elbow connectors, and leaf metric badges.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_matrix_2x2": {
                "description": "Arrowed X/Y strategic matrix with four structured quadrant containers and positioned item pills.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_equal",
            },
            "diagram_layered_stack": {
                "description": "Horizontal operating-model or architecture bands with nested capability cards and optional vertical governance rails.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_transformation_shift": {
                "description": "From -> To rows pairing muted current-state cards, directional chevron arrows, and highlighted target-state cards.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_equal",
            },
            "diagram_gantt_roadmap": {
                "description": "Workstream implementation roadmap with timeline header, horizontal phase bars, milestone diamonds, and status column.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "comparison_table": {
                "description": "Consulting comparison matrix with horizontal-only borders, right-aligned metrics, focal column highlight, and geometric Harvey Balls.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_porters_five_forces": {
                "description": "Industry attractiveness diagram centering Competitive Rivalry surrounded by four directional force cards with threat-intensity badges.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_matrix_3x3": {
                "description": "Nine-box GE-McKinsey portfolio or 3x3 risk-heatmap matrix with color-coded zones, plotted items, and optional mitigation sidebar.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_65_35",
            },
            "diagram_tam_sam_som": {
                "description": "Concentric TAM/SAM/SOM market-sizing circles paired with right-aligned sizing callout cards, CAGR badges, and assumption bullets.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_equal",
            },
            "diagram_funnel": {
                "description": "Multi-stage tapered conversion or sales-pipeline trapezoid funnel paired with stage conversion rates and drop-off annotations.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_65_35",
            },
            "diagram_swot_tows": {
                "description": "Structured 2x2 SWOT or strategic TOWS grid contrasting internal strengths/weaknesses against external opportunities/threats.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "2_col_equal",
            },
            "diagram_business_model_canvas": {
                "description": "Nine-block Osterwalder Business Model Canvas mapping partners, activities, resources, value propositions, channels, segments, cost, and revenue.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_fishbone": {
                "description": "Ishikawa root-cause fishbone diagram connecting top and bottom causal category ribs into a horizontal spine and problem-statement head.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
            "diagram_hub_and_spoke": {
                "description": "Central hub node radially connected to 4 to 7 spoke nodes for McKinsey 7S, stakeholder ecosystems, or platform architectures.",
                "canvas_mode": "light",
                "show_header_rule": True,
                "show_footer": True,
                "default_grid": "1_col",
            },
        },
    }
    return tokens


def discover_pdfs(input_path: Path) -> list[Path]:
    if input_path.is_file():
        if input_path.suffix.lower() != ".pdf":
            raise ValueError(f"Input file is not a PDF: {input_path}")
        return [input_path]
    if input_path.is_dir():
        pdfs = sorted(input_path.glob("*.pdf"))
        if not pdfs:
            pdfs = sorted(input_path.rglob("*.pdf"))
        if not pdfs:
            raise ValueError(f"No PDF files found under: {input_path}")
        return pdfs
    raise FileNotFoundError(f"Input path does not exist: {input_path}")


def resolve_default_schema() -> Path | None:
    candidate = Path(__file__).resolve().parent.parent / "resources" / "style_tokens.schema.json"
    return candidate if candidate.is_file() else None


def validate_tokens(tokens: dict[str, Any], schema_path: Path) -> None:
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator_cls = jsonschema.validators.validator_for(schema)
    validator_cls.check_schema(schema)
    validator = validator_cls(schema)
    errors = sorted(validator.iter_errors(tokens), key=lambda e: list(e.absolute_path))
    if errors:
        messages = [
            f"  - {'.'.join(str(p) for p in err.absolute_path) or '<root>'}: {err.message}"
            for err in errors[:15]
        ]
        raise jsonschema.ValidationError(
            f"Output failed schema validation against {schema_path}:\n" + "\n".join(messages)
        )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract corporate slide design-system tokens from PDFs using pypdf and pdfplumber."
    )
    parser.add_argument(
        "--input",
        required=True,
        type=Path,
        help="Path to a single PDF file or a directory of PDF files.",
    )
    parser.add_argument(
        "--output",
        required=True,
        type=Path,
        help="Destination JSON file path for extracted style tokens.",
    )
    parser.add_argument(
        "--max-pages-per-deck",
        type=int,
        default=25,
        help="Maximum representative pages inspected per PDF (default: 25).",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=4,
        help="Number of worker processes for directory extraction (default: 4).",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=None,
        help="Path to style_tokens.schema.json for Draft 2020-12 validation.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path = args.input.resolve()
    output_path = args.output.resolve()
    schema_path = args.schema.resolve() if args.schema else resolve_default_schema()

    pdfs = discover_pdfs(input_path)
    results: list[dict[str, Any]] = []

    worker_count = max(1, min(args.workers, len(pdfs)))
    if worker_count == 1 or len(pdfs) == 1:
        for pdf in pdfs:
            results.append(analyze_single_pdf(str(pdf), args.max_pages_per_deck))
    else:
        with ProcessPoolExecutor(max_workers=worker_count) as pool:
            futures = {
                pool.submit(analyze_single_pdf, str(pdf), args.max_pages_per_deck): pdf
                for pdf in pdfs
            }
            for fut in as_completed(futures):
                pdf = futures[fut]
                try:
                    results.append(fut.result())
                except Exception as exc:
                    results.append(
                        {
                            "file": pdf.name,
                            "failed": True,
                            "error": str(exc),
                            "total_pages": 0,
                            "pages_scanned": 0,
                            "landscape_pages": 0,
                            "portrait_pages": 0,
                            "widescreen_16x9_pages": 0,
                            "other_landscape_pages": 0,
                            "page_sizes": {},
                            "pypdf_fonts": {},
                            "pypdf_fill_colors": {},
                            "pypdf_stroke_colors": {},
                            "bg_colors": {},
                            "text_colors": {},
                            "vector_fill_colors": {},
                            "vector_stroke_colors": {},
                            "font_char_counts": {},
                            "font_page_counts": {},
                            "font_sizes_by_font": {},
                            "zone_sizes": {},
                            "margins_left": [],
                            "margins_right": [],
                            "margins_top": [],
                            "margins_bottom": [],
                            "header_divider_ys": [],
                            "footer_top_ys": [],
                            "content_top_ys": [],
                            "x_cluster_bins": {},
                            "linewidths_norm": {},
                        }
                    )

    tokens = synthesize_tokens(results, input_path)

    if schema_path is not None:
        validate_tokens(tokens, schema_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(tokens, indent=2) + "\n", encoding="utf-8")

    stats = tokens["meta"]["corpus_stats"]
    print(
        f"Extracted tokens from {stats['pdfs_scanned']} PDF(s) "
        f"({stats['pages_scanned']} pages sampled: {stats['landscape_pages']} landscape, "
        f"{stats['portrait_pages']} portrait; {stats['pdfs_failed']} failed) -> {output_path}"
    )
    if schema_path is not None:
        print(f"Schema validation passed: {schema_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
