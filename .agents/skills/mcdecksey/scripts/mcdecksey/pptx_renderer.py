"""Native Microsoft PowerPoint (.pptx) compiler powered by python-pptx."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION, XL_MARKER_STYLE
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Pt

from .ir import (
    DeckIR,
    ImageIR,
    LineIR,
    NativePptxChartIR,
    Paragraph,
    ShapeIR,
    TableIR,
)
from .tokens import contrast_text_color, hex_to_rgb_tuple

_SHAPE_MAP = {
    "rect": MSO_SHAPE.RECTANGLE,
    "round_rect": MSO_SHAPE.ROUNDED_RECTANGLE,
    "ellipse": MSO_SHAPE.OVAL,
    "pentagon": MSO_SHAPE.PENTAGON,
    "chevron": MSO_SHAPE.CHEVRON,
    "diamond": MSO_SHAPE.DIAMOND,
    "right_arrow": MSO_SHAPE.RIGHT_ARROW,
    "pie": MSO_SHAPE.PIE,
}

_ALIGN_MAP = {
    "left": PP_ALIGN.LEFT,
    "center": PP_ALIGN.CENTER,
    "right": PP_ALIGN.RIGHT,
}

_VALIGN_MAP = {
    "top": MSO_ANCHOR.TOP,
    "middle": MSO_ANCHOR.MIDDLE,
    "bottom": MSO_ANCHOR.BOTTOM,
}

_DASH_MAP = {
    "solid": MSO_LINE_DASH_STYLE.SOLID,
    "dash": MSO_LINE_DASH_STYLE.DASH,
    "dot": MSO_LINE_DASH_STYLE.ROUND_DOT,
}


def _rgb(hex_color: str) -> RGBColor:
    r, g, b = hex_to_rgb_tuple(hex_color)
    return RGBColor(r, g, b)


def _strip_shadow(shape) -> None:
    """Enforce zero drop shadows on every shape."""
    shape.shadow.inherit = False
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is None:
        return
    for existing in sp_pr.findall(qn("a:effectLst")):
        sp_pr.remove(existing)
    sp_pr.append(parse_xml(f"<a:effectLst {nsdecls('a')}/>"))


def _set_pie_angles(shape, start_deg: float, sweep_deg: float) -> None:
    """Set exact OOXML start/end angles (in 60,000ths of a degree) on a PIE shape."""
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is None:
        return
    prst_geom = sp_pr.find(qn("a:prstGeom"))
    if prst_geom is None:
        return
    av_lst = prst_geom.find(qn("a:avLst"))
    if av_lst is not None:
        prst_geom.remove(av_lst)
    st_ang = int(round((start_deg % 360.0) * 60000.0))
    en_ang = int(round(((start_deg + sweep_deg) % 360.0) * 60000.0))
    new_av = parse_xml(
        f'<a:avLst {nsdecls("a")}>'
        f'<a:gd name="adj1" fmla="val {st_ang}"/>'
        f'<a:gd name="adj2" fmla="val {en_ang}"/>'
        f"</a:avLst>"
    )
    prst_geom.append(new_av)


def _set_round_rect_radius(shape, adj_val: int = 25000) -> None:
    """Set subtle pill/card corner radius on rounded rectangles."""
    sp_pr = shape._element.find(qn("p:spPr"))
    if sp_pr is None:
        return
    prst_geom = sp_pr.find(qn("a:prstGeom"))
    if prst_geom is None:
        return
    av_lst = prst_geom.find(qn("a:avLst"))
    if av_lst is not None:
        prst_geom.remove(av_lst)
    prst_geom.append(
        parse_xml(
            f'<a:avLst {nsdecls("a")}>'
            f'<a:gd name="adj" fmla="val {adj_val}"/>'
            f"</a:avLst>"
        )
    )


def _populate_text_frame(tf, paragraphs: list[Paragraph], valign: str, padding: tuple[float, float, float, float]) -> None:
    """Populate a python-pptx text_frame from IR Paragraphs."""
    tf.word_wrap = True
    tf.vertical_anchor = _VALIGN_MAP.get(valign, MSO_ANCHOR.TOP)
    tf.margin_left = Pt(padding[0])
    tf.margin_top = Pt(padding[1])
    tf.margin_right = Pt(padding[2])
    tf.margin_bottom = Pt(padding[3])

    if not paragraphs:
        tf.paragraphs[0].text = ""
        return

    for idx, p_ir in enumerate(paragraphs):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = _ALIGN_MAP.get(p_ir.align, PP_ALIGN.LEFT)
        if p_ir.space_before > 0:
            p.space_before = Pt(p_ir.space_before)
        if p_ir.space_after > 0:
            p.space_after = Pt(p_ir.space_after)
        if p_ir.line_spacing and p_ir.line_spacing != 1.0:
            p.line_spacing = p_ir.line_spacing

        for run_ir in p_ir.runs:
            run = p.add_run()
            run.text = run_ir.text
            run.font.name = run_ir.font_family
            run.font.size = Pt(run_ir.font_size)
            run.font.bold = run_ir.bold
            run.font.italic = run_ir.italic
            run.font.color.rgb = _rgb(run_ir.color)


def _render_shape(slide, elem: ShapeIR) -> None:
    r = elem.rect
    if elem.kind == "textbox":
        shp = slide.shapes.add_textbox(Pt(r.x), Pt(r.y), Pt(r.w), Pt(r.h))
        if elem.fill:
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(elem.fill)
        else:
            shp.fill.background()
        shp.line.fill.background()
    else:
        mso_kind = _SHAPE_MAP.get(elem.kind, MSO_SHAPE.RECTANGLE)
        shp = slide.shapes.add_shape(mso_kind, Pt(r.x), Pt(r.y), Pt(r.w), Pt(r.h))
        if elem.fill:
            shp.fill.solid()
            shp.fill.fore_color.rgb = _rgb(elem.fill)
        else:
            shp.fill.background()
        if elem.stroke and elem.stroke_width > 0:
            shp.line.color.rgb = _rgb(elem.stroke)
            shp.line.width = Pt(elem.stroke_width)
            if elem.stroke_dash in _DASH_MAP:
                shp.line.dash_style = _DASH_MAP[elem.stroke_dash]
        else:
            shp.line.fill.background()

        if elem.kind == "pie":
            _set_pie_angles(shp, elem.start_angle, elem.sweep_angle)
        elif elem.kind == "round_rect":
            _set_round_rect_radius(shp, 32000 if r.h <= 24.0 else 12000)

    _strip_shadow(shp)
    if elem.paragraphs:
        _populate_text_frame(shp.text_frame, elem.paragraphs, elem.valign, elem.padding)


def _render_line(slide, elem: LineIR) -> None:
    conn = slide.shapes.add_connector(
        MSO_CONNECTOR.STRAIGHT,
        Pt(elem.x1),
        Pt(elem.y1),
        Pt(elem.x2),
        Pt(elem.y2),
    )
    conn.line.color.rgb = _rgb(elem.color)
    conn.line.width = Pt(elem.width)
    if elem.dash in _DASH_MAP:
        conn.line.dash_style = _DASH_MAP[elem.dash]

    # Native OOXML arrowheads
    ln = conn.line._get_or_add_ln()
    if elem.start_arrow:
        ln.append(parse_xml(f'<a:headEnd {nsdecls("a")} type="triangle" w="med" len="med"/>'))
    if elem.end_arrow:
        ln.append(parse_xml(f'<a:tailEnd {nsdecls("a")} type="triangle" w="med" len="med"/>'))
    _strip_shadow(conn)


def _set_cell_borders(
    cell,
    *,
    top_hex: str | None = None,
    top_pt: float = 0.0,
    bottom_hex: str | None = None,
    bottom_pt: float = 0.0,
) -> None:
    """Configure horizontal-only borders on a python-pptx table cell (strictly zero vertical borders)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        for existing in tc_pr.findall(qn(tag)):
            tc_pr.remove(existing)

    # Strictly no left/right vertical borders
    tc_pr.append(parse_xml(f'<a:lnL {nsdecls("a")} w="0"><a:noFill/></a:lnL>'))
    tc_pr.append(parse_xml(f'<a:lnR {nsdecls("a")} w="0"><a:noFill/></a:lnR>'))

    if top_hex and top_pt > 0:
        w_emu = int(round(top_pt * 12700))
        tc_pr.append(
            parse_xml(
                f'<a:lnT {nsdecls("a")} w="{w_emu}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{top_hex.lstrip("#")}"/></a:solidFill>'
                f"</a:lnT>"
            )
        )
    else:
        tc_pr.append(parse_xml(f'<a:lnT {nsdecls("a")} w="0"><a:noFill/></a:lnT>'))

    if bottom_hex and bottom_pt > 0:
        w_emu = int(round(bottom_pt * 12700))
        tc_pr.append(
            parse_xml(
                f'<a:lnB {nsdecls("a")} w="{w_emu}" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{bottom_hex.lstrip("#")}"/></a:solidFill>'
                f"</a:lnB>"
            )
        )
    else:
        tc_pr.append(parse_xml(f'<a:lnB {nsdecls("a")} w="0"><a:noFill/></a:lnB>'))


def _render_table(slide, elem: TableIR) -> None:
    n_rows = len(elem.rows)
    n_cols = len(elem.col_widths)
    if n_rows == 0 or n_cols == 0:
        return

    r = elem.rect
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Pt(r.x), Pt(r.y), Pt(r.w), Pt(r.h))
    tbl = tbl_shape.table

    # Disable default PowerPoint banded style quirks
    tbl.first_row = False
    tbl.horz_banding = False
    tbl.vert_banding = False
    tbl.last_row = False

    for ci, cw in enumerate(elem.col_widths):
        tbl.columns[ci].width = Pt(cw)
    for ri, rh in enumerate(elem.row_heights):
        tbl.rows[ri].height = Pt(rh)

    for ri, row_cells in enumerate(elem.rows):
        is_header = ri == 0
        is_last = ri == n_rows - 1
        for ci, cell_ir in enumerate(row_cells):
            cell = tbl.cell(ri, ci)
            if cell_ir.fill:
                cell.fill.solid()
                cell.fill.fore_color.rgb = _rgb(cell_ir.fill)
            else:
                cell.fill.background()

            cell.vertical_anchor = _VALIGN_MAP.get(cell_ir.valign, MSO_ANCHOR.MIDDLE)
            cell.margin_left = Pt(6.0)
            cell.margin_right = Pt(6.0)
            cell.margin_top = Pt(3.0)
            cell.margin_bottom = Pt(3.0)

            # Borders: horizontal only
            if is_header and elem.header_style == "minimal":
                _set_cell_borders(
                    cell,
                    top_hex=elem.header_border_color,
                    top_pt=1.0,
                    bottom_hex=elem.header_border_color,
                    bottom_pt=1.5,
                )
            elif is_header:
                _set_cell_borders(cell, bottom_hex=elem.header_border_color, bottom_pt=0.75)
            elif is_last:
                _set_cell_borders(cell, bottom_hex=elem.header_border_color, bottom_pt=1.0)
            else:
                _set_cell_borders(cell, bottom_hex=elem.border_color, bottom_pt=0.5)

            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = _ALIGN_MAP.get(cell_ir.align, PP_ALIGN.LEFT)
            if cell_ir.harvey is None and cell_ir.pill is None:
                run = p.add_run()
                run.text = cell_ir.text
                run.font.name = cell_ir.font_family
                run.font.size = Pt(cell_ir.font_size)
                run.font.bold = cell_ir.bold
                run.font.italic = cell_ir.italic
                run.font.color.rgb = _rgb(cell_ir.text_color)
            else:
                p.text = ""


def _strip_chart_frame(chart_shape) -> None:
    """Remove default PowerPoint outer border and shadow from a chart container."""
    chart_space = chart_shape.chart._chartSpace
    sp_pr = chart_space.find(qn("c:spPr"))
    if sp_pr is not None:
        chart_space.remove(sp_pr)
    chart_space.append(
        parse_xml(
            f'<c:spPr {nsdecls("c", "a")}>'
            f"<a:noFill/>"
            f"<a:ln><a:noFill/></a:ln>"
            f"</c:spPr>"
        )
    )


def _render_native_chart(slide, elem: NativePptxChartIR, deck: DeckIR) -> None:
    tokens = deck.tokens
    chart_data = CategoryChartData()
    cats = list(elem.categories)
    series_list = list(elem.series)

    # For horizontal bar, reverse order so first item appears at top cleanly
    if elem.chart_type == "horizontal_bar":
        cats = list(reversed(cats))
        series_list = [
            {**s, "values": list(reversed(s.get("values", [])))}
            for s in series_list
        ]

    chart_data.categories = cats
    if elem.chart_type == "100_stacked_column":
        n_cat = max(1, len(cats))
        totals = [
            sum(max(0.0, float(s["values"][ci])) if ci < len(s["values"]) else 0.0 for s in series_list) or 1.0
            for ci in range(n_cat)
        ]
        for ser in series_list:
            norm_vals = [
                (max(0.0, float(ser["values"][ci])) / totals[ci]) if ci < len(ser["values"]) else 0.0
                for ci in range(n_cat)
            ]
            chart_data.add_series(ser["name"], norm_vals)
    else:
        for ser in series_list:
            chart_data.add_series(ser["name"], ser["values"])

    xl_map = {
        "clustered_column": XL_CHART_TYPE.COLUMN_CLUSTERED,
        "stacked_column": XL_CHART_TYPE.COLUMN_STACKED,
        "100_stacked_column": XL_CHART_TYPE.COLUMN_STACKED_100,
        "horizontal_bar": XL_CHART_TYPE.BAR_CLUSTERED,
        "line": XL_CHART_TYPE.LINE_MARKERS,
        "donut": XL_CHART_TYPE.DOUGHNUT,
    }
    xl_type = xl_map.get(elem.chart_type, XL_CHART_TYPE.COLUMN_CLUSTERED)
    r = elem.rect
    chart_shape = slide.shapes.add_chart(xl_type, Pt(r.x), Pt(r.y), Pt(r.w), Pt(r.h), chart_data)
    chart = chart_shape.chart
    _strip_chart_frame(chart_shape)

    chart.has_title = False
    chart.has_legend = elem.show_legend
    if elem.show_legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP
        chart.legend.include_in_layout = False
        chart.legend.font.name = tokens.body_font
        chart.legend.font.size = Pt(8.5)
        chart.legend.font.color.rgb = _rgb(tokens.text_secondary)

    plot = chart.plots[0]
    plot.has_data_labels = elem.show_data_labels

    # Donut styling
    if elem.chart_type == "donut":
        # Set 56% hole size via OOXML
        doughnut_chart = plot._element
        hole = doughnut_chart.find(qn("c:holeSize"))
        if hole is not None:
            doughnut_chart.remove(hole)
        doughnut_chart.append(parse_xml(f'<c:holeSize {nsdecls("c")} val="56"/>'))
        seg_colors = series_list[0].get("colors", tokens.chart_categorical)
        for pi, pt in enumerate(plot.series[0].points):
            col = seg_colors[pi % len(seg_colors)]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = _rgb(col)
            pt.format.line.color.rgb = _rgb(tokens.bg_light)
            pt.format.line.width = Pt(1.5)
        # Render overlays (center KPI)
        for ov in elem.pptx_overlays:
            if isinstance(ov, ShapeIR):
                _render_shape(slide, ov)
            elif isinstance(ov, LineIR):
                _render_line(slide, ov)
        return

    # Bar / Column / Line axis restraint (zero vertical gridlines, crisp baseline)
    cat_axis = chart.category_axis
    val_axis = chart.value_axis
    cat_axis.has_major_gridlines = False
    cat_axis.has_minor_gridlines = False
    cat_axis.tick_labels.font.name = tokens.body_font
    cat_axis.tick_labels.font.size = Pt(8.5)
    cat_axis.tick_labels.font.color.rgb = _rgb(tokens.text_secondary)
    cat_axis.format.line.color.rgb = _rgb(tokens.rule_axis)
    cat_axis.format.line.width = Pt(0.75)

    val_axis.has_minor_gridlines = False
    if elem.chart_type == "line":
        val_axis.visible = True
        val_axis.has_major_gridlines = True
        val_axis.major_gridlines.format.line.color.rgb = _rgb(tokens.rule_gridline)
        val_axis.major_gridlines.format.line.width = Pt(0.5)
        val_axis.tick_labels.font.name = tokens.body_font
        val_axis.tick_labels.font.size = Pt(8.0)
        val_axis.tick_labels.font.color.rgb = _rgb(tokens.text_muted)
        val_axis.format.line.fill.background()
    else:
        # Consulting standard: direct data labels replace noisy Y-axis ticks on column/bar charts
        val_axis.visible = False
        val_axis.has_major_gridlines = False
        val_axis.format.line.fill.background()

    if elem.y_min is not None:
        val_axis.minimum_scale = elem.y_min
    if elem.y_max is not None:
        val_axis.maximum_scale = elem.y_max

    if elem.chart_type in ("clustered_column", "stacked_column", "100_stacked_column", "horizontal_bar"):
        plot.gap_width = 85 if elem.chart_type == "clustered_column" else 75

    # Series fills, strokes, markers, and direct data labels
    hl_indices = set(elem.extra.get("highlight_indices", []))
    n_cats = len(cats)
    for si, (ser_obj, ser_spec) in enumerate(zip(plot.series, series_list, strict=False)):
        col = ser_spec.get("color", tokens.chart_categorical[si % len(tokens.chart_categorical)])
        if elem.chart_type == "line":
            ser_obj.format.line.color.rgb = _rgb(col)
            ser_obj.format.line.width = Pt(tokens.chart_line_pt)
            if ser_spec.get("dashed"):
                ser_obj.format.line.dash_style = MSO_LINE_DASH_STYLE.DASH
            ser_obj.marker.style = XL_MARKER_STYLE.CIRCLE
            ser_obj.marker.size = 6
            ser_obj.marker.format.fill.solid()
            ser_obj.marker.format.fill.fore_color.rgb = _rgb(col)
            ser_obj.marker.format.line.color.rgb = _rgb(tokens.bg_light)
            ser_obj.marker.format.line.width = Pt(0.75)
        else:
            ser_obj.format.fill.solid()
            ser_obj.format.fill.fore_color.rgb = _rgb(col)
            ser_obj.format.line.fill.background()
            if elem.chart_type == "horizontal_bar" and len(series_list) == 1 and hl_indices:
                for pi, pt in enumerate(ser_obj.points):
                    orig_idx = (n_cats - 1) - pi
                    pcol = tokens.chart_focal if orig_idx in hl_indices else tokens.chart_muted
                    pt.format.fill.solid()
                    pt.format.fill.fore_color.rgb = _rgb(pcol)

        if elem.show_data_labels:
            dls = ser_obj.data_labels
            dls.show_value = True
            dls.number_format = elem.number_format
            dls.number_format_is_linked = False
            dls.font.name = tokens.body_font
            dls.font.size = Pt(8.0)
            if elem.chart_type in ("stacked_column", "100_stacked_column"):
                dls.position = XL_LABEL_POSITION.CENTER
                dls.font.color.rgb = _rgb(contrast_text_color(col))
                dls.font.bold = False
            elif elem.chart_type == "line":
                dls.position = XL_LABEL_POSITION.ABOVE if si == 0 else XL_LABEL_POSITION.BELOW
                dls.font.color.rgb = _rgb(col if ser_spec.get("focal") or si == 0 else tokens.text_secondary)
                dls.font.bold = bool(ser_spec.get("focal") or si == 0)
            else:
                dls.position = XL_LABEL_POSITION.OUTSIDE_END
                dls.font.color.rgb = _rgb(tokens.text_primary)
                dls.font.bold = bool(ser_spec.get("focal") or len(series_list) == 1)

    # Precision vector overlays (CAGR bridge arrow + oval badge, stacked totals, forecast line)
    for ov in elem.pptx_overlays:
        if isinstance(ov, ShapeIR):
            _render_shape(slide, ov)
        elif isinstance(ov, LineIR):
            _render_line(slide, ov)


def _render_image(slide: Any, elem: ImageIR, tokens: Any) -> None:
    """Render an ImageIR with aspect-ratio-preserving fit, or a clean frame if local file is unavailable."""
    r = elem.rect
    p = Path(elem.path) if elem.path else None
    if p is not None and p.is_file():
        left, top, width, height = r.x, r.y, r.w, r.h
        try:
            from PIL import Image as PILImage

            with PILImage.open(p) as im:
                iw, ih = im.size
            if iw > 0 and ih > 0 and elem.fit == "contain":
                scale = min(r.w / iw, r.h / ih)
                width = iw * scale
                height = ih * scale
                left = r.x + (r.w - width) / 2.0
                top = r.y + (r.h - height) / 2.0
        except Exception:
            pass
        pic = slide.shapes.add_picture(str(p), Pt(left), Pt(top), width=Pt(width), height=Pt(height))
        if elem.border_color and elem.border_width > 0:
            pic.line.color.rgb = _rgb(elem.border_color)
            pic.line.width = Pt(elem.border_width)
        return

    # Clean consulting placeholder card when only a remote URL or missing path is provided
    label = elem.alt_text or (elem.url or elem.path or "Image Placeholder")
    ph = ShapeIR(
        id=f"{elem.id}_ph",
        kind="round_rect",
        rect=r,
        fill=tokens.surface_subtle,
        stroke=elem.border_color or tokens.card_border,
        stroke_width=elem.border_width or 0.75,
        paragraphs=[
            Paragraph.simple(
                label,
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
    _render_shape(slide, ph)


def render_pptx(deck: DeckIR, out_path: str | Path) -> Path:
    """Render DeckIR to a native editable .pptx file."""
    prs = Presentation()
    prs.slide_width = Pt(deck.width_pt)
    prs.slide_height = Pt(deck.height_pt)
    blank_layout = prs.slide_layouts[6]

    for slide_ir in deck.slides:
        slide = prs.slides.add_slide(blank_layout)
        # Solid slide background
        bg_fill = slide.background.fill
        bg_fill.solid()
        bg_fill.fore_color.rgb = _rgb(slide_ir.background)

        for elem in slide_ir.elements:
            if isinstance(elem, ShapeIR):
                _render_shape(slide, elem)
            elif isinstance(elem, LineIR):
                _render_line(slide, elem)
            elif isinstance(elem, TableIR):
                _render_table(slide, elem)
            elif isinstance(elem, NativePptxChartIR):
                _render_native_chart(slide, elem, deck)
            elif isinstance(elem, ImageIR):
                _render_image(slide, elem, deck.tokens)

        if slide_ir.notes:
            slide.notes_slide.notes_text_frame.text = slide_ir.notes

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out))
    return out
