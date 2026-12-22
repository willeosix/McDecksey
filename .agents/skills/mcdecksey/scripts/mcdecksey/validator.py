"""Built-in geometry, bounds, anti-overlap, PPTX, and Google Slides payload validator."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pptx import Presentation

from .ir import (
    DeckIR,
    ImageIR,
    LineIR,
    NativePptxChartIR,
    Rect,
    ShapeIR,
    SlideIR,
    TableIR,
)

PLACEHOLDER_RE = re.compile(r"\b(?:lorem ipsum|tbd|todo:|placeholder)\b|\[insert\b", re.IGNORECASE)
GENERIC_TOPIC_TITLES = {
    "overview",
    "market overview",
    "executive summary",
    "introduction",
    "background",
    "agenda",
    "summary",
    "next steps",
    "conclusion",
    "financials",
}


@dataclass
class ValidationReport:
    """Structured geometry, math, OOXML, and content validation result."""

    passed: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    advisories: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    def add_error(self, msg: str) -> None:
        self.passed = False
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)

    def add_advisory(self, msg: str) -> None:
        self.advisories.append(msg)


def _check_rect_in_bounds(
    label: str,
    r: Rect,
    max_w: float,
    max_h: float,
    report: ValidationReport,
    tol: float = 0.75,
) -> None:
    if r.w <= 0 or r.h <= 0:
        report.add_error(f"{label}: non-positive dimensions w={r.w:.2f}, h={r.h:.2f}")
        return
    if r.x < -tol or r.y < -tol or r.right > max_w + tol or r.bottom > max_h + tol:
        report.add_error(
            f"{label}: out of bounds [{r.x:.1f}, {r.y:.1f}, {r.right:.1f}, {r.bottom:.1f}] "
            f"vs canvas [0..{max_w:.1f}] x [0..{max_h:.1f}]"
        )


def _validate_slide_ir(slide: SlideIR, max_w: float, max_h: float, report: ValidationReport) -> None:
    """Check every element in SlideIR for canvas bounds and unintended sibling overlaps."""
    strict_boxes: list[tuple[str, str, Rect]] = []  # (id, role, rect)
    title_rect: Rect | None = None
    divider_y: float | None = None
    source_rect: Rect | None = None

    for elem in slide.elements:
        if isinstance(elem, ShapeIR):
            _check_rect_in_bounds(f"Slide {slide.index} ({slide.id}) shape {elem.id}", elem.rect, max_w, max_h, report)
            if elem.id.endswith("_title") and elem.role == "chrome":
                title_rect = elem.rect
            elif elem.id.endswith("_source") and elem.role == "chrome":
                source_rect = elem.rect
            if not elem.allow_overlap and elem.role not in ("background", "accent"):
                strict_boxes.append((elem.id, elem.role, elem.rect))
        elif isinstance(elem, LineIR):
            if elem.id.endswith("_hdiv") and elem.role == "chrome":
                divider_y = elem.y1
            if (
                elem.x1 < -1.0
                or elem.x2 < -1.0
                or elem.y1 < -1.0
                or elem.y2 < -1.0
                or elem.x1 > max_w + 1.0
                or elem.x2 > max_w + 1.0
                or elem.y1 > max_h + 1.0
                or elem.y2 > max_h + 1.0
            ):
                report.add_error(
                    f"Slide {slide.index} ({slide.id}) line {elem.id}: endpoint out of bounds "
                    f"({elem.x1:.1f},{elem.y1:.1f})->({elem.x2:.1f},{elem.y2:.1f})"
                )
        elif isinstance(elem, TableIR):
            _check_rect_in_bounds(f"Slide {slide.index} ({slide.id}) table {elem.id}", elem.rect, max_w, max_h, report)
            strict_boxes.append((elem.id, "table", elem.rect))
        elif isinstance(elem, NativePptxChartIR):
            _check_rect_in_bounds(f"Slide {slide.index} ({slide.id}) chart {elem.id}", elem.rect, max_w, max_h, report)
            strict_boxes.append((elem.id, "chart", elem.rect))
            for sub in elem.pptx_overlays:
                if isinstance(sub, ShapeIR):
                    _check_rect_in_bounds(
                        f"Slide {slide.index} ({slide.id}) overlay {sub.id}", sub.rect, max_w, max_h, report
                    )

    # Verify action title does not cross header divider rule
    if title_rect is not None and divider_y is not None:
        if title_rect.bottom > divider_y + 0.5:
            report.add_error(
                f"Slide {slide.index} ({slide.id}): action_title bottom ({title_rect.bottom:.1f}pt) "
                f"overlaps header divider ({divider_y:.1f}pt)"
            )

    # Verify content boxes do not collide with footer source bar
    if source_rect is not None:
        for eid, role, rect in strict_boxes:
            if role == "chrome":
                continue
            if rect.bottom > source_rect.y - 2.0:
                report.add_error(
                    f"Slide {slide.index} ({slide.id}): element {eid} bottom ({rect.bottom:.1f}pt) "
                    f"invades footer zone ({source_rect.y:.1f}pt)"
                )

    # Pairwise unintended overlap check among non-contained strict sibling boxes
    n = len(strict_boxes)
    for i in range(n):
        id_a, role_a, ra = strict_boxes[i]
        for j in range(i + 1, n):
            id_b, role_b, rb = strict_boxes[j]
            # Intentional containment (one fully inside the other) is allowed
            if ra.contains(rb, tol=2.0) or rb.contains(ra, tol=2.0):
                continue
            inter = ra.intersection_area(rb)
            if inter <= 6.0:
                continue
            min_area = min(ra.area, rb.area)
            ratio = inter / max(1.0, min_area)
            if ratio > 0.08:
                report.add_error(
                    f"Slide {slide.index} ({slide.id}): unintended overlap ({inter:.1f}pt², {ratio*100:.0f}%) "
                    f"between {id_a} [{role_a}] and {id_b} [{role_b}]"
                )


def validate_pptx_file(pptx_path: Path, expected_slides: int, max_w: float, max_h: float, report: ValidationReport) -> None:
    """Re-open serialized .pptx and verify slide dimensions and shape bounds."""
    prs = Presentation(str(pptx_path))
    w_pt = prs.slide_width.pt
    h_pt = prs.slide_height.pt
    if abs(w_pt - max_w) > 1.0 or abs(h_pt - max_h) > 1.0:
        report.add_error(f"PPTX canvas mismatch: got {w_pt:.1f}x{h_pt:.1f}pt, expected {max_w:.1f}x{max_h:.1f}pt")
    if len(prs.slides) != expected_slides:
        report.add_error(f"PPTX slide count mismatch: got {len(prs.slides)}, expected {expected_slides}")

    shape_count = 0
    for s_idx, slide in enumerate(prs.slides, start=1):
        for sh_idx, shp in enumerate(slide.shapes):
            shape_count += 1
            x = shp.left.pt
            y = shp.top.pt
            w = shp.width.pt
            h = shp.height.pt
            # Connectors can have 0 width or 0 height (perfectly horizontal/vertical lines)
            if x < -1.5 or y < -1.5 or (x + w) > max_w + 1.5 or (y + h) > max_h + 1.5:
                report.add_error(
                    f"PPTX slide {s_idx} shape #{sh_idx} ({shp.name}): out of bounds "
                    f"[{x:.1f}, {y:.1f}, {x + w:.1f}, {y + h:.1f}] on {max_w:.1f}x{max_h:.1f}pt"
                )
    report.stats["pptx_shapes_checked"] = shape_count


def _validate_rgb_floats(obj: Any, path: str, report: ValidationReport) -> None:
    if isinstance(obj, dict):
        if "rgbColor" in obj and isinstance(obj["rgbColor"], dict):
            rgb = obj["rgbColor"]
            for ch in ("red", "green", "blue"):
                val = rgb.get(ch)
                if val is not None and (not isinstance(val, (int, float)) or val < 0.0 or val > 1.0):
                    report.add_error(f"GSlides REST {path}.rgbColor.{ch}={val} outside [0.0, 1.0]")
        for k, v in obj.items():
            _validate_rgb_floats(v, f"{path}.{k}", report)
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _validate_rgb_floats(item, f"{path}[{idx}]", report)


def validate_gslides_rest_file(rest_path: Path, expected_slides: int, report: ValidationReport) -> None:
    """Validate serialized Google Slides REST batchUpdate JSON on 720x405 pt."""
    data = json.loads(rest_path.read_text(encoding="utf-8"))
    ps = data.get("pageSize", {})
    pw = ps.get("width", {}).get("magnitude")
    ph = ps.get("height", {}).get("magnitude")
    if pw != 720 or ph != 405:
        report.add_error(f"GSlides REST pageSize mismatch: got {pw}x{ph}, expected 720x405 PT")

    reqs = data.get("requests", [])
    if not isinstance(reqs, list) or not reqs:
        report.add_error("GSlides REST requests array is empty")
        return

    slide_count = 0
    elem_count = 0
    for idx, req in enumerate(reqs):
        if "createSlide" in req:
            slide_count += 1
        for key in ("createShape", "createTable", "createLine"):
            if key in req:
                elem_count += 1
                ep = req[key].get("elementProperties", {})
                sz = ep.get("size", {})
                tr = ep.get("transform", {})
                w = float(sz.get("width", {}).get("magnitude", 0.0))
                h = float(sz.get("height", {}).get("magnitude", 0.0))
                tx = float(tr.get("translateX", 0.0))
                ty = float(tr.get("translateY", 0.0))
                sc_x = float(tr.get("scaleX", 1.0))
                sc_y = float(tr.get("scaleY", 1.0))
                x_min = min(tx, tx + w * sc_x)
                x_max = max(tx, tx + w * sc_x)
                y_min = min(ty, ty + h * sc_y)
                y_max = max(ty, ty + h * sc_y)
                if x_min < -0.75 or y_min < -0.75 or x_max > 720.75 or y_max > 405.75:
                    report.add_error(
                        f"GSlides REST request[{idx}] {key} ({req[key].get('objectId')}): "
                        f"out of 720x405pt bounds [{x_min:.1f}, {y_min:.1f}, {x_max:.1f}, {y_max:.1f}]"
                    )
        _validate_rgb_floats(req, f"requests[{idx}]", report)

    if slide_count != expected_slides:
        report.add_error(f"GSlides REST slide count mismatch: got {slide_count}, expected {expected_slides}")
    report.stats["gslides_rest_requests"] = len(reqs)
    report.stats["gslides_rest_elements"] = elem_count


def validate_gslides_cli_file(cli_path: Path, report: ValidationReport) -> None:
    """Validate serialized gslides mutate batch CLI JSON array on 720x405 pt."""
    ops = json.loads(cli_path.read_text(encoding="utf-8"))
    if not isinstance(ops, list) or not ops:
        report.add_error("GSlides CLI payload must be a non-empty JSON array")
        return

    for idx, op in enumerate(ops):
        cmd = op.get("op")
        if not cmd:
            report.add_error(f"GSlides CLI op[{idx}]: missing 'op'")
            continue
        if cmd in ("add-textbox", "add-shape", "add-table", "add-line"):
            x = float(op.get("x", 0.0))
            y = float(op.get("y", 0.0))
            w = float(op.get("width", 0.0))
            h = float(op.get("height", 0.0))
            if x < -0.75 or y < -0.75 or x + w > 720.75 or y + h > 405.75:
                report.add_error(
                    f"GSlides CLI op[{idx}] {cmd}: out of 720x405pt bounds [{x:.1f}, {y:.1f}, {x + w:.1f}, {y + h:.1f}]"
                )
    report.stats["gslides_cli_commands"] = len(ops)


def _validate_content_and_math(
    slide: SlideIR,
    density_mode: str,
    report: ValidationReport,
) -> None:
    """Check placeholder leaks, waterfall math reconciliation, and word-budget advisories."""
    sid = f"Slide {slide.index} ({slide.id})"

    # 1. Placeholder leak check across rendered shapes & tables
    for elem in slide.elements:
        if isinstance(elem, ImageIR):
            _check_rect_in_bounds(f"{sid} {elem.id}", elem.rect, 960.0, 540.0, report)
            continue
        if isinstance(elem, ShapeIR):
            full_text = " ".join(r.text for p in elem.paragraphs for r in p.runs if r.text)
            if full_text and PLACEHOLDER_RE.search(full_text):
                report.add_error(f"{sid} {elem.id}: placeholder text detected ('{full_text[:60]}')")
            if density_mode == "speaker_led" and elem.role == "text":
                for p in elem.paragraphs:
                    ptxt = "".join(r.text for r in p.runs).strip()
                    if ptxt.startswith("\u2022") and len(ptxt.split()) > 24:
                        report.add_advisory(
                            f"{sid} {elem.id}: speaker_led bullet has {len(ptxt.split())} words (target <= 24)"
                        )

    # 2. Action-title word budget & generic topic-label advisory
    action_title = str(slide.meta.get("action_title") or "").strip()
    if action_title and slide.archetype not in ("cover_dark", "cover_light", "section_divider", "closing_cta"):
        words = action_title.split()
        if len(words) > 16:
            report.add_advisory(f"{sid}: action_title has {len(words)} words (recommended <= 15)")
        if action_title.lower().rstrip(".:") in GENERIC_TOPIC_TITLES:
            report.add_advisory(
                f"{sid}: action_title '{action_title}' reads as a topic label rather than an insight sentence"
            )

    # 3. Waterfall math reconciliation (if raw_spec contains a waterfall chart)
    raw_spec = slide.meta.get("raw_spec") if isinstance(slide.meta.get("raw_spec"), dict) else {}
    content = raw_spec.get("content") if isinstance(raw_spec.get("content"), dict) else raw_spec
    chart = content.get("chart") if isinstance(content.get("chart"), dict) else None
    if chart and str(chart.get("type", "")).strip().lower() == "waterfall":
        steps = chart.get("steps") or []
        if len(steps) >= 2:
            running = float(steps[0].get("value", 0.0))
            for st_idx, step in enumerate(steps[1:], start=1):
                stype = str(step.get("type", "delta")).strip().lower()
                val = float(step.get("value", 0.0))
                if stype == "delta":
                    running += val
                elif stype in ("total", "subtotal"):
                    tol = max(0.25, 0.02 * max(abs(running), abs(val)))
                    if abs(running - val) > tol:
                        report.add_error(
                            f"{sid} waterfall step[{st_idx}] '{step.get('label', '')}': "
                            f"expected {running:.2f} from prior steps, got {val:.2f}"
                        )
                    running = val


def _validate_ooxml_package(pptx_path: Path, report: ValidationReport) -> None:
    """Verify OOXML zip structure and well-formed XML across slides, presentation, and charts."""
    try:
        with zipfile.ZipFile(pptx_path, "r") as zf:
            names = set(zf.namelist())
            if "ppt/presentation.xml" not in names:
                report.add_error("OOXML: missing ppt/presentation.xml")
                return
            checked = 0
            for name in sorted(names):
                if name.startswith(("ppt/presentation.xml", "ppt/slides/slide", "ppt/charts/chart")) and name.endswith(".xml"):
                    try:
                        ET.fromstring(zf.read(name))
                        checked += 1
                    except ET.ParseError as exc:
                        report.add_error(f"OOXML: malformed XML in {name}: {exc}")
            report.stats["ooxml_xml_parts_checked"] = checked
    except zipfile.BadZipFile as exc:
        report.add_error(f"OOXML: corrupt zip archive: {exc}")


def write_repair_packet(
    report: ValidationReport,
    deck: DeckIR,
    out_path: str | Path,
    *,
    preview_dir: Path | None = None,
) -> Path:
    """Emit a structured repair_packet.json mapping issues to slide IDs and preview images."""
    slide_issues: dict[str, dict[str, Any]] = {}
    slide_re = re.compile(r"Slide (\d+) \(([^)]+)\)")

    def _bucket(severity: str, msg: str) -> None:
        m = slide_re.search(msg)
        if m:
            sidx = int(m.group(1))
            sid = m.group(2)
        else:
            sidx = 0
            sid = "deck"
        entry = slide_issues.setdefault(
            sid,
            {
                "slide_index": sidx,
                "slide_id": sid,
                "preview_png": str((preview_dir / f"slide_{sidx:02d}.png").resolve())
                if preview_dir and sidx > 0
                else None,
                "errors": [],
                "warnings": [],
                "advisories": [],
            },
        )
        entry[severity].append(msg)

    for e in report.errors:
        _bucket("errors", e)
    for w in report.warnings:
        _bucket("warnings", w)
    for a in report.advisories:
        _bucket("advisories", a)

    packet = {
        "passed": report.passed,
        "title": deck.title,
        "density_mode": deck.tokens.density_mode,
        "surface_mode": deck.tokens.surface_mode,
        "error_count": len(report.errors),
        "warning_count": len(report.warnings),
        "advisory_count": len(report.advisories),
        "stats": report.stats,
        "items": sorted(slide_issues.values(), key=lambda x: x["slide_index"]),
    }
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def validate_deck(
    deck: DeckIR,
    *,
    pptx_path: Path | None = None,
    gslides_rest_path: Path | None = None,
    gslides_cli_path: Path | None = None,
) -> ValidationReport:
    """Run full IR, math, OOXML, and serialized output validation for PowerPoint and Google Slides."""
    report = ValidationReport()
    report.stats["slides"] = len(deck.slides)
    report.stats["pptx_canvas_pt"] = f"{deck.width_pt:.0f}x{deck.height_pt:.0f}"
    report.stats["gslides_canvas_pt"] = "720x405"

    for slide in deck.slides:
        _validate_slide_ir(slide, deck.width_pt, deck.height_pt, report)
        _validate_content_and_math(slide, deck.tokens.density_mode, report)

    # Layout variety check: flag 3+ consecutive content slides using the exact same archetype
    content_slides = [
        s for s in deck.slides if s.archetype not in ("cover_dark", "cover_light", "section_divider", "closing_cta")
    ]
    run_len = 1
    for i in range(1, len(content_slides)):
        if content_slides[i].archetype == content_slides[i - 1].archetype:
            run_len += 1
            if run_len == 3:
                report.add_advisory(
                    f"Slide {content_slides[i].index} ({content_slides[i].id}): "
                    f"3 consecutive slides use '{content_slides[i].archetype}'; vary layouts to avoid visual monotony"
                )
        else:
            run_len = 1

    if pptx_path is not None and pptx_path.is_file():
        validate_pptx_file(pptx_path, len(deck.slides), deck.width_pt, deck.height_pt, report)
        _validate_ooxml_package(pptx_path, report)

    if gslides_rest_path is not None and gslides_rest_path.is_file():
        validate_gslides_rest_file(gslides_rest_path, len(deck.slides), report)

    if gslides_cli_path is not None and gslides_cli_path.is_file():
        validate_gslides_cli_file(gslides_cli_path, report)

    return report
