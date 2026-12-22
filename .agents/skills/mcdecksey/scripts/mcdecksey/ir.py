"""Intermediate Representation (IR), 12-column snap grid, and text layout engine."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from .tokens import DesignTokens


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in canonical PowerPoint points (pt)."""

    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2.0

    @property
    def cy(self) -> float:
        return self.y + self.h / 2.0

    @property
    def area(self) -> float:
        return max(0.0, self.w) * max(0.0, self.h)

    def inset(self, left: float = 0.0, top: float = 0.0, right: float = 0.0, bottom: float = 0.0) -> Rect:
        return Rect(
            x=self.x + left,
            y=self.y + top,
            w=max(1.0, self.w - left - right),
            h=max(1.0, self.h - top - bottom),
        )

    def intersection_area(self, other: Rect) -> float:
        ix = max(0.0, min(self.right, other.right) - max(self.x, other.x))
        iy = max(0.0, min(self.bottom, other.bottom) - max(self.y, other.y))
        return ix * iy

    def contains(self, other: Rect, tol: float = 2.0) -> bool:
        return (
            other.x >= self.x - tol
            and other.y >= self.y - tol
            and other.right <= self.right + tol
            and other.bottom <= self.bottom + tol
        )


@dataclass
class TextRun:
    """Styled inline text span."""

    text: str
    font_family: str = "Arial"
    font_size: float = 10.5
    bold: bool = False
    italic: bool = False
    color: str = "#1F2937"


@dataclass
class Paragraph:
    """Paragraph of one or more runs."""

    runs: list[TextRun]
    align: str = "left"  # left | center | right
    space_before: float = 0.0
    space_after: float = 2.0
    line_spacing: float = 1.15
    bullet: bool = False

    @classmethod
    def simple(
        cls,
        text: str,
        *,
        font_family: str = "Arial",
        font_size: float = 10.5,
        bold: bool = False,
        italic: bool = False,
        color: str = "#1F2937",
        align: str = "left",
        space_before: float = 0.0,
        space_after: float = 2.0,
        line_spacing: float = 1.15,
        bullet: bool = False,
    ) -> Paragraph:
        return cls(
            runs=[
                TextRun(
                    text=text,
                    font_family=font_family,
                    font_size=font_size,
                    bold=bold,
                    italic=italic,
                    color=color,
                )
            ],
            align=align,
            space_before=space_before,
            space_after=space_after,
            line_spacing=line_spacing,
            bullet=bullet,
        )


@dataclass
class ShapeIR:
    """Vector shape or text box."""

    id: str
    kind: str  # rect | round_rect | ellipse | pentagon | chevron | diamond | right_arrow | pie | textbox
    rect: Rect
    fill: str | None = None
    stroke: str | None = None
    stroke_width: float = 0.0
    stroke_dash: str = "solid"  # solid | dash | dot
    paragraphs: list[Paragraph] = field(default_factory=list)
    valign: str = "top"  # top | middle | bottom
    padding: tuple[float, float, float, float] = (4.0, 3.0, 4.0, 3.0)  # L, T, R, B in pt
    start_angle: float = 0.0  # degrees clockwise from 12 o'clock for pie
    sweep_angle: float = 90.0  # degrees clockwise for pie
    role: str = "content"  # background | container | accent | chart_bar | chart_label | text | badge | harvey | chrome | connector
    group: str = ""
    z_index: int = 10
    allow_overlap: bool = False


@dataclass
class LineIR:
    """Crisp straight line or arrow segment."""

    id: str
    x1: float
    y1: float
    x2: float
    y2: float
    color: str = "#D0D7DE"
    width: float = 0.75
    dash: str = "solid"  # solid | dash | dot
    start_arrow: bool = False
    end_arrow: bool = False
    role: str = "connector"
    group: str = ""
    z_index: int = 20


@dataclass
class TableCellIR:
    """Single table cell specification."""

    text: str = ""
    fill: str | None = None
    text_color: str = "#1F2937"
    font_family: str = "Arial"
    font_size: float = 9.0
    bold: bool = False
    italic: bool = False
    align: str = "left"
    valign: str = "middle"
    harvey: int | None = None  # 0 | 25 | 50 | 75 | 100
    pill: tuple[str, str, str] | None = None  # (label, bg_hex, fg_hex)


@dataclass
class TableIR:
    """Consulting table with horizontal-only rules and optional Harvey Ball overlays."""

    id: str
    rect: Rect
    col_widths: list[float]
    row_heights: list[float]
    rows: list[list[TableCellIR]]
    header_style: str = "dark"  # dark | minimal
    border_color: str = "#D0D7DE"
    header_border_color: str = "#051C2C"
    role: str = "table"
    group: str = ""
    z_index: int = 15


@dataclass
class NativePptxChartIR:
    """Native editable python-pptx chart + vector companion shapes for Google Slides."""

    id: str
    rect: Rect
    chart_type: str  # clustered_column | stacked_column | 100_stacked_column | horizontal_bar | line | donut
    categories: list[str]
    series: list[dict[str, Any]]  # [{"name": str, "values": [float], "color": str, "focal": bool, "dashed": bool}]
    number_format: str = "#,##0"
    value_prefix: str = ""
    value_suffix: str = ""
    decimals: int = 0
    show_legend: bool = True
    legend_position: str = "top"
    show_data_labels: bool = True
    y_min: float | None = None
    y_max: float | None = None
    extra: dict[str, Any] = field(default_factory=dict)
    gslides_elements: list[ShapeIR | LineIR] = field(default_factory=list)
    pptx_overlays: list[ShapeIR | LineIR] = field(default_factory=list)
    role: str = "chart"
    group: str = ""
    z_index: int = 15


@dataclass
class ImageIR:
    """Embedded raster image (logo, photo, or product mockup) with aspect-ratio fit."""

    id: str
    rect: Rect
    path: str | None = None  # Local filesystem path for .pptx embedding
    url: str | None = None  # Public HTTPS URL for Google Slides createImage / add-image
    fit: str = "contain"  # contain | cover | stretch
    alt_text: str = ""
    border_color: str | None = None
    border_width: float = 0.0
    role: str = "image"
    group: str = ""
    z_index: int = 16
    allow_overlap: bool = False


SlideElement = ShapeIR | LineIR | TableIR | NativePptxChartIR | ImageIR


@dataclass
class SlideIR:
    """Single compiled slide."""

    index: int  # 1-based
    id: str
    archetype: str
    background: str = "#FFFFFF"
    elements: list[SlideElement] = field(default_factory=list)
    notes: str = ""
    meta: dict[str, Any] = field(default_factory=dict)

    def add(self, elem: SlideElement) -> None:
        self.elements.append(elem)

    def extend(self, elems: list[SlideElement]) -> None:
        self.elements.extend(elems)


@dataclass
class DeckIR:
    """Complete compiled presentation."""

    title: str
    theme: str
    font_mode: str
    width_pt: float
    height_pt: float
    tokens: DesignTokens
    slides: list[SlideIR] = field(default_factory=list)


class Grid12:
    """Deterministic 12-column snap grid for widescreen 16:9 and classic 4:3 canvases."""

    def __init__(self, tokens: DesignTokens) -> None:
        self.tokens = tokens
        self.w = tokens.width_pt
        self.h = tokens.height_pt
        if abs(self.w - 960.0) < 1e-3:
            self.margin_left = 40.0
            self.margin_right = 40.0
            self.gutter = 14.0
        else:
            self.margin_left = 32.0
            self.margin_right = 32.0
            self.gutter = 10.0

        self.usable_w = self.w - self.margin_left - self.margin_right
        self.col_w = (self.usable_w - 11.0 * self.gutter) / 12.0

        # Canonical vertical bands (540pt height for both 16:9 and 4:3)
        self.kicker_y = 16.0
        self.title_y = 22.0
        self.title_y_with_kicker = 29.0
        self.divider_y = 84.0
        self.subtitle_y = 89.0
        self.content_top = 94.0
        self.content_top_with_subtitle = 112.0
        self.content_bottom = 496.0
        self.footer_y = 506.0
        self.footer_h = 20.0

    def col_x(self, col_1based: int) -> float:
        """Left x coordinate of 1-based column (1..12)."""
        c = max(1, min(12, col_1based))
        return self.margin_left + (c - 1) * (self.col_w + self.gutter)

    def span_w(self, span: int) -> float:
        """Width spanning `span` columns including internal gutters."""
        s = max(1, min(12, span))
        return s * self.col_w + (s - 1) * self.gutter

    def rect(self, col_1based: int, span: int, y: float, h: float) -> Rect:
        return Rect(x=self.col_x(col_1based), y=y, w=self.span_w(span), h=h)

    def content_rect(self, has_subtitle: bool = False) -> Rect:
        top = self.content_top_with_subtitle if has_subtitle else self.content_top
        return Rect(
            x=self.margin_left,
            y=top,
            w=self.usable_w,
            h=self.content_bottom - top,
        )

    def split_columns(
        self,
        spans: list[int],
        y: float,
        h: float,
    ) -> list[Rect]:
        """Return Rects snapped to the 12-column grid for given integer spans summing to <= 12."""
        rects: list[Rect] = []
        col = 1
        for sp in spans:
            rects.append(self.rect(col, sp, y, h))
            col += sp
        return rects

    def split_equal(self, n: int, y: float, h: float, gutter: float | None = None) -> list[Rect]:
        """Split full usable width into n equal columns (snaps cleanly to 12-col when n divides 12)."""
        if n in (1, 2, 3, 4, 6) and gutter is None:
            sp = 12 // n
            return self.split_columns([sp] * n, y, h)
        g = self.gutter if gutter is None else gutter
        each_w = (self.usable_w - (n - 1) * g) / n
        return [Rect(self.margin_left + i * (each_w + g), y, each_w, h) for i in range(n)]


# ---------------------------------------------------------------------------
# Text measurement & auto-fit helpers
# ---------------------------------------------------------------------------

_NARROW_CHARS = set("ilIjtfr1.,;:'|!()[] ")
_WIDE_CHARS = set("WMmwGOQD@%&")


def estimate_text_width_pt(text: str, font_size: float, font_family: str = "Arial", bold: bool = False) -> float:
    """Conservative width estimate in points to prevent clipping across Georgia and Arial."""
    if not text:
        return 0.0
    is_serif = font_family.lower() in ("georgia", "bower", "times new roman")
    base = 0.56 if is_serif else 0.53
    if bold:
        base *= 1.07
    total = 0.0
    for ch in text:
        if ch in _NARROW_CHARS:
            total += base * 0.52
        elif ch in _WIDE_CHARS:
            total += base * 1.38
        elif ch.isupper():
            total += base * 1.16
        else:
            total += base
    return total * font_size


def estimate_wrapped_lines(
    text: str,
    max_width_pt: float,
    font_size: float,
    font_family: str = "Arial",
    bold: bool = False,
) -> int:
    """Estimate number of wrapped lines for text inside max_width_pt."""
    if not text or max_width_pt <= 4.0:
        return 1
    total_lines = 0
    for raw_line in text.split("\n"):
        words = raw_line.split()
        if not words:
            total_lines += 1
            continue
        lines = 1
        cur_w = 0.0
        space_w = estimate_text_width_pt(" ", font_size, font_family, bold)
        for word in words:
            ww = estimate_text_width_pt(word, font_size, font_family, bold)
            if cur_w == 0.0:
                if ww > max_width_pt:
                    extra = max(1, math.ceil(ww / max_width_pt))
                    lines += extra - 1
                    cur_w = ww % max_width_pt
                else:
                    cur_w = ww
            elif cur_w + space_w + ww <= max_width_pt:
                cur_w += space_w + ww
            else:
                lines += 1
                cur_w = ww
        total_lines += lines
    return max(1, total_lines)


def fit_font_size(
    text: str,
    box_w: float,
    box_h: float,
    *,
    font_family: str = "Arial",
    bold: bool = False,
    max_pt: float = 21.0,
    min_pt: float = 13.0,
    max_lines: int = 2,
    line_spacing: float = 1.15,
    pad_x: float = 4.0,
    pad_y: float = 2.0,
) -> float:
    """Find largest font size in [min_pt, max_pt] that fits cleanly inside box_w x box_h."""
    avail_w = max(12.0, box_w - pad_x)
    avail_h = max(10.0, box_h - pad_y)
    size = max_pt
    while size >= min_pt:
        lines = estimate_wrapped_lines(text, avail_w, size, font_family, bold)
        needed_h = lines * size * line_spacing
        if lines <= max_lines and needed_h <= avail_h:
            return round(size, 1)
        size -= 0.5
    return min_pt


def format_value(
    value: float,
    *,
    prefix: str = "",
    suffix: str = "",
    decimals: int = 0,
    signed: bool = False,
) -> str:
    """Format numeric data label consistently."""
    sign = "+" if signed and value > 0 else ("-" if value < 0 else "")
    abs_val = abs(value)
    if decimals == 0:
        num = f"{abs_val:,.0f}"
    else:
        num = f"{abs_val:,.{decimals}f}"
    return f"{sign}{prefix}{num}{suffix}"


def wrap_label(text: str, max_chars: int = 14) -> str:
    """Insert clean line breaks in category labels to prevent horizontal label collision."""
    if len(text) <= max_chars or "\n" in text:
        return text
    words = text.split()
    if len(words) <= 1:
        return text
    lines: list[str] = []
    cur = words[0]
    for w in words[1:]:
        if len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return "\n".join(lines[:3])
