"""Cross-platform slide PNG renderer, thumbnail contact sheet builder, and palette auditioner."""

from __future__ import annotations

import copy
import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from .archetypes import compile_deck_ir
from .pptx_renderer import render_pptx
from .tokens import DesignTokens, apply_color_overrides


def render_pptx_to_pngs(
    pptx_path: str | Path,
    out_dir: str | Path,
    *,
    width: int = 1600,
    height: int = 900,
) -> list[Path]:
    """Export every slide of a .pptx file to PNGs using PowerPoint COM (Windows) or LibreOffice + PyMuPDF."""
    src = Path(pptx_path).resolve()
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    if not src.is_file():
        raise FileNotFoundError(f"PPTX not found: {src}")

    # 1. Windows PowerPoint COM (fastest, highest fidelity on Windows)
    if sys.platform == "win32":
        try:
            import win32com.client

            ppt = win32com.client.Dispatch("PowerPoint.Application")
            prs = ppt.Presentations.Open(str(src), WithWindow=False)
            paths: list[Path] = []
            try:
                for idx, slide in enumerate(prs.Slides, start=1):
                    out_png = dest / f"slide_{idx:02d}.png"
                    slide.Export(str(out_png), "PNG", width, height)
                    paths.append(out_png)
            finally:
                prs.Close()
                ppt.Quit()
            return paths
        except Exception:
            pass

    # 2. Cross-platform LibreOffice headless -> PDF -> PyMuPDF PNGs
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if soffice:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            proc = subprocess.run(
                [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(tmp_dir), str(src)],
                capture_output=True,
                text=True,
                check=False,
            )
            pdf_file = tmp_dir / f"{src.stem}.pdf"
            if proc.returncode == 0 and pdf_file.is_file():
                import fitz

                doc = fitz.open(str(pdf_file))
                paths = []
                try:
                    for idx, page in enumerate(doc, start=1):
                        out_png = dest / f"slide_{idx:02d}.png"
                        pix = page.get_pixmap(dpi=150)
                        pix.save(str(out_png))
                        paths.append(out_png)
                finally:
                    doc.close()
                return paths

    raise RuntimeError(
        "Could not render PPTX preview: neither Microsoft PowerPoint COM (Windows) nor LibreOffice (`soffice`) was available."
    )


def build_contact_sheet(
    png_paths: list[Path],
    out_path: str | Path,
    *,
    labels: list[str] | None = None,
    cols: int = 3,
    tile_w: int = 640,
    tile_h: int = 360,
    pad: int = 20,
    header_h: int = 26,
) -> Path:
    """Stitch slide PNGs into a single labeled visual-QA contact sheet."""
    if not png_paths:
        raise ValueError("No PNG images provided for contact sheet")

    n = len(png_paths)
    actual_cols = max(1, min(cols, n))
    rows = math.ceil(n / actual_cols)

    cell_w = tile_w
    cell_h = tile_h + header_h
    sheet_w = pad + actual_cols * (cell_w + pad)
    sheet_h = pad + rows * (cell_h + pad)

    sheet = Image.new("RGB", (sheet_w, sheet_h), (241, 245, 249))
    draw = ImageDraw.Draw(sheet)

    for idx, p in enumerate(png_paths):
        r = idx // actual_cols
        c = idx % actual_cols
        x = pad + c * (cell_w + pad)
        y = pad + r * (cell_h + pad)

        label = labels[idx] if labels and idx < len(labels) else f"Slide {idx + 1:02d}"
        # Header bar
        draw.rectangle([x, y, x + cell_w, y + header_h], fill=(15, 23, 42))
        draw.text((x + 10, y + 7), label, fill=(255, 255, 255))

        # Tile image
        with Image.open(p) as im:
            resized = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            sheet.paste(resized, (x, y + header_h))
        draw.rectangle([x, y, x + cell_w, y + cell_h], outline=(203, 213, 225), width=2)

    out = Path(out_path).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(str(out), format="PNG")
    return out


def run_style_audition(
    spec: dict[str, Any],
    base_tokens: DesignTokens,
    palettes: list[str],
    out_dir: str | Path,
    *,
    base_dir: Path | None = None,
) -> Path:
    """Render 2 representative slides per candidate palette and stitch audition_sheet.png."""
    dest = Path(out_dir).resolve()
    dest.mkdir(parents=True, exist_ok=True)

    slides = spec.get("slides", [])
    sample_slides = slides[:2] if len(slides) >= 2 else slides[:1]
    sample_spec = copy.deepcopy(spec)
    sample_spec["slides"] = sample_slides

    all_pngs: list[Path] = []
    all_labels: list[str] = []

    for pal in palettes:
        tok = apply_color_overrides(copy.deepcopy(base_tokens), palette=pal)
        deck = compile_deck_ir(sample_spec, tok, base_dir=base_dir)
        pal_dir = dest / f"audition_{pal}"
        pptx_file = pal_dir / f"{pal}.pptx"
        render_pptx(deck, pptx_file)
        pngs = render_pptx_to_pngs(pptx_file, pal_dir, width=1280, height=720)
        for idx, p in enumerate(pngs, start=1):
            all_pngs.append(p)
            all_labels.append(f"{pal}  |  Slide {idx}")

    cols = max(1, len(sample_slides))
    return build_contact_sheet(all_pngs, dest / "audition_sheet.png", labels=all_labels, cols=cols)
