"""Built-in geometry, bounds, anti-overlap, PPTX, and Google Slides payload validator."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pptx import Presentation

from .ir import (
    DeckIR,
    LineIR,
    NativePptxChartIR,
    Rect,
    ShapeIR,
    SlideIR,
    TableIR,
)


@dataclass
class ValidationReport:
    """Structured geometry and output validation result."""

    passed: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)

    def add_error(self, msg: str) -> None:
        self.passed = False
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)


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


def validate_deck(
    deck: DeckIR,
    *,
    pptx_path: Path | None = None,
    gslides_rest_path: Path | None = None,
    gslides_cli_path: Path | None = None,
) -> ValidationReport:
    """Run full IR + serialized output validation for PowerPoint and Google Slides."""
    report = ValidationReport()
    report.stats["slides"] = len(deck.slides)
    report.stats["pptx_canvas_pt"] = f"{deck.width_pt:.0f}x{deck.height_pt:.0f}"
    report.stats["gslides_canvas_pt"] = "720x405"

    for slide in deck.slides:
        _validate_slide_ir(slide, deck.width_pt, deck.height_pt, report)

    if pptx_path is not None and pptx_path.is_file():
        validate_pptx_file(pptx_path, len(deck.slides), deck.width_pt, deck.height_pt, report)

    if gslides_rest_path is not None and gslides_rest_path.is_file():
        validate_gslides_rest_file(gslides_rest_path, len(deck.slides), report)

    if gslides_cli_path is not None and gslides_cli_path.is_file():
        validate_gslides_cli_file(gslides_cli_path, report)

    return report
