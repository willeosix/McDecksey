#!/usr/bin/env python3
"""Export print-ready Speaker Script and Executive/Research Pre-Read Memo HTML companions from deck_spec.json.

Usage:
  python export_companions.py --spec deck_spec.json [--preview-dir qa/preview] \
      [--out-script speaker_script.html] [--out-memo preread_memo.html] [--embed-images]
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import sys
from pathlib import Path
from typing import Any


def _img_src(png_path: Path | None, out_html: Path, embed: bool) -> str | None:
    if png_path is None or not png_path.is_file():
        return None
    if embed:
        b64 = base64.b64encode(png_path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    try:
        rel = os.path.relpath(png_path.resolve(), out_html.resolve().parent)
        return rel.replace("\\", "/")
    except ValueError:
        return png_path.resolve().as_uri()


def _slide_heading(slide: dict[str, Any], idx: int) -> str:
    content = slide.get("content") if isinstance(slide.get("content"), dict) else {}
    return str(
        slide.get("action_title")
        or slide.get("title")
        or content.get("title")
        or content.get("section_title")
        or f"Slide {idx}"
    ).strip()


def _extract_takeaway(slide: dict[str, Any]) -> str:
    content = slide.get("content") if isinstance(slide.get("content"), dict) else {}
    raw = (
        slide.get("key_takeaway")
        or slide.get("key_takeaways")
        or content.get("key_takeaway")
        or content.get("key_takeaways")
    )
    if isinstance(raw, dict):
        return str(raw.get("text") or raw.get("body") or "").strip()
    if isinstance(raw, list):
        return " | ".join(str(x).strip() for x in raw if str(x).strip())
    return str(raw or "").strip()


def _notes_paragraphs(slide: dict[str, Any]) -> list[str]:
    notes = slide.get("notes")
    if isinstance(notes, list):
        return [str(p).strip() for p in notes if str(p).strip()]
    if isinstance(notes, str) and notes.strip():
        return [p.strip() for p in notes.strip().split("\n\n") if p.strip()]
    return []


def render_speaker_script_html(
    spec: dict[str, Any],
    *,
    out_path: Path,
    preview_dir: Path | None = None,
    embed_images: bool = False,
) -> Path:
    """Build a print-first, one-slide-per-page podium speaker script."""
    meta = spec.get("meta") if isinstance(spec.get("meta"), dict) else {}
    title = html.escape(str(meta.get("title") or "Presentation Speaker Script"))
    subtitle = html.escape(str(meta.get("subtitle") or ""))
    lang = str(meta.get("language") or "en").strip().lower()
    no_notes_lbl = "Tidak ada catatan pembicara untuk slide ini." if lang == "id" else "No speaker notes provided for this slide."
    notes_hdr = "Catatan Pembicara" if lang == "id" else "Speaker Notes"

    pages_html: list[str] = []
    for idx, slide in enumerate(spec.get("slides", []), start=1):
        heading = html.escape(_slide_heading(slide, idx))
        kicker = html.escape(str(slide.get("kicker") or slide.get("section") or f"Slide {idx:02d}"))
        takeaway = html.escape(_extract_takeaway(slide))
        png = preview_dir / f"slide_{idx:02d}.png" if preview_dir else None
        src = _img_src(png, out_path, embed_images)
        img_block = (
            f'<div class="slide-frame"><img src="{src}" alt="Slide {idx:02d}" /></div>'
            if src
            else f'<div class="slide-frame placeholder">Slide {idx:02d} ({html.escape(str(slide.get("archetype", "")))})</div>'
        )
        notes = _notes_paragraphs(slide)
        notes_block = (
            "".join(f"<p>{html.escape(p)}</p>" for p in notes)
            if notes
            else f'<p class="muted">{html.escape(no_notes_lbl)}</p>'
        )
        kt_block = f'<div class="takeaway"><strong>Key Takeaway:</strong> {takeaway}</div>' if takeaway else ""
        pages_html.append(
            f"""
            <section class="script-page">
              <header class="page-head">
                <span class="kicker">{kicker}</span>
                <span class="slide-num">Slide {idx:02d}</span>
              </header>
              <h2>{heading}</h2>
              {img_block}
              {kt_block}
              <div class="notes-box">
                <div class="notes-label">{notes_hdr}</div>
                {notes_block}
              </div>
            </section>
            """
        )

    doc = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8" />
<title>{title} — Speaker Script</title>
<style>
  :root {{ --ink: #1A1A19; --muted: #5C6470; --rule: #DDE2E8; --accent: #051C2C; --bg: #FBFBFA; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; color: var(--ink); background: var(--bg); line-height: 1.55; }}
  .doc-header {{ max-width: 820px; margin: 32px auto 16px; padding: 0 24px 16px; border-bottom: 1px solid var(--accent); }}
  .doc-header h1 {{ font-family: Georgia, serif; font-size: 26px; margin: 0 0 6px; color: var(--accent); }}
  .doc-header p {{ margin: 0; color: var(--muted); font-size: 13px; }}
  .script-page {{ max-width: 820px; margin: 24px auto; padding: 24px; background: #FFFFFF; border: 1px solid var(--rule); page-break-after: always; }}
  .page-head {{ display: flex; justify-content: space-between; font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 6px; }}
  .script-page h2 {{ font-family: Georgia, serif; font-size: 18px; margin: 0 0 14px; color: var(--accent); }}
  .slide-frame {{ border: 1px solid var(--rule); background: #F4F6F9; margin-bottom: 14px; }}
  .slide-frame img {{ display: block; width: 100%; height: auto; }}
  .slide-frame.placeholder {{ padding: 48px 16px; text-align: center; color: var(--muted); font-size: 13px; }}
  .takeaway {{ border-left: 3px solid var(--accent); padding: 8px 12px; background: #F4F6F9; font-size: 13px; margin-bottom: 14px; }}
  .notes-label {{ font-size: 11px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 6px; }}
  .notes-box p {{ margin: 0 0 10px; font-size: 14px; }}
  .muted {{ color: var(--muted); font-style: italic; }}
  @media print {{
    body {{ background: #FFFFFF; }}
    .doc-header {{ display: none; }}
    .script-page {{ border: none; margin: 0; padding: 12px 0; }}
  }}
</style>
</head>
<body>
  <header class="doc-header">
    <h1>{title}</h1>
    <p>{subtitle}</p>
  </header>
  {"".join(pages_html)}
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def render_preread_memo_html(
    spec: dict[str, Any],
    *,
    out_path: Path,
    preview_dir: Path | None = None,
    embed_images: bool = False,
) -> Path:
    """Build a single-column executive or research pre-read article from deck_spec.json."""
    meta = spec.get("meta") if isinstance(spec.get("meta"), dict) else {}
    title = html.escape(str(meta.get("title") or "Executive Pre-Read"))
    subtitle = html.escape(str(meta.get("subtitle") or ""))
    author = html.escape(str(meta.get("author") or meta.get("client") or ""))
    date_str = html.escape(str(meta.get("date") or ""))
    lang = str(meta.get("language") or "en").strip().lower()
    src_prefix = "Sumber:" if lang == "id" else "Source:"
    refs_hdr = "Daftar Sumber" if lang == "id" else "Sources & References"

    sections_html: list[str] = []
    sources_collected: list[str] = []

    for idx, slide in enumerate(spec.get("slides", []), start=1):
        arch = str(slide.get("archetype", "")).lower()
        if arch in ("cover_dark", "cover_light"):
            continue
        heading = html.escape(_slide_heading(slide, idx))
        kicker = html.escape(str(slide.get("kicker") or slide.get("section") or ""))
        sub = html.escape(str(slide.get("subtitle") or ""))
        takeaway = html.escape(_extract_takeaway(slide))
        raw_src = str(slide.get("source") or "").strip()
        if raw_src and raw_src not in sources_collected:
            sources_collected.append(raw_src)

        png = preview_dir / f"slide_{idx:02d}.png" if preview_dir else None
        src = _img_src(png, out_path, embed_images)
        fig_block = (
            f'<figure><img src="{src}" alt="Exhibit {idx:02d}" />'
            + (f"<figcaption>{html.escape(src_prefix)} {html.escape(raw_src)}</figcaption>" if raw_src else "")
            + "</figure>"
            if src
            else ""
        )
        notes = _notes_paragraphs(slide)
        prose_block = "".join(f"<p>{html.escape(p)}</p>" for p in notes)
        kt_block = f'<aside class="kt"><strong>Key Takeaway:</strong> {takeaway}</aside>' if takeaway else ""
        kicker_block = f'<div class="kicker">{kicker}</div>' if kicker else ""
        sub_block = f'<p class="lead">{sub}</p>' if sub else ""

        sections_html.append(
            f"""
            <article class="memo-section">
              {kicker_block}
              <h2>{heading}</h2>
              {sub_block}
              {fig_block}
              {kt_block}
              {prose_block}
            </article>
            """
        )

    meta_line = "  |  ".join(x for x in (author, date_str) if x)
    sources_html = ""
    if sources_collected:
        lis = "".join(f"<li>{html.escape(s)}</li>" for s in sources_collected)
        sources_html = f'<footer class="sources"><h3>{refs_hdr}</h3><ol>{lis}</ol></footer>'

    doc = f"""<!DOCTYPE html>
<html lang="{html.escape(lang)}">
<head>
<meta charset="utf-8" />
<title>{title} — Pre-Read Memo</title>
<style>
  :root {{ --ink: #1A1A19; --muted: #5C6470; --rule: #E2E6EC; --accent: #051C2C; --bg: #FBFBFA; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: Arial, Helvetica, sans-serif; color: var(--ink); background: var(--bg); line-height: 1.65; }}
  main {{ max-width: 720px; margin: 40px auto 72px; padding: 0 24px; }}
  .hero {{ padding-bottom: 24px; border-bottom: 1.5px solid var(--accent); margin-bottom: 32px; }}
  .hero h1 {{ font-family: Georgia, serif; font-size: 32px; line-height: 1.2; margin: 0 0 10px; color: var(--accent); }}
  .hero .sub {{ font-size: 16px; color: var(--muted); margin: 0 0 12px; }}
  .hero .meta {{ font-size: 12px; color: var(--muted); letter-spacing: 0.04em; }}
  .memo-section {{ padding-bottom: 28px; margin-bottom: 28px; border-bottom: 1px solid var(--rule); }}
  .kicker {{ font-size: 11px; font-weight: bold; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-bottom: 4px; }}
  .memo-section h2 {{ font-family: Georgia, serif; font-size: 21px; line-height: 1.28; margin: 0 0 8px; color: var(--accent); }}
  .lead {{ font-size: 14px; color: var(--muted); margin: 0 0 14px; }}
  figure {{ margin: 16px 0; }}
  figure img {{ display: block; width: 100%; height: auto; border: 1px solid var(--rule); }}
  figcaption {{ font-size: 11px; color: var(--muted); margin-top: 6px; }}
  .kt {{ border-left: 3px solid var(--accent); padding: 10px 14px; background: #F2F5F9; font-size: 13.5px; margin: 14px 0; }}
  .memo-section p {{ font-size: 14.5px; margin: 0 0 10px; }}
  .sources {{ margin-top: 32px; font-size: 13px; color: var(--muted); }}
  .sources h3 {{ font-family: Georgia, serif; font-size: 15px; color: var(--accent); margin: 0 0 8px; }}
  .sources ol {{ padding-left: 18px; margin: 0; }}
  @media print {{ body {{ background: #FFFFFF; }} main {{ margin: 0; max-width: 100%; }} }}
</style>
</head>
<body>
  <main>
    <header class="hero">
      <h1>{title}</h1>
      <p class="sub">{subtitle}</p>
      <div class="meta">{meta_line}</div>
    </header>
    {"".join(sections_html)}
    {sources_html}
  </main>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export print-ready Speaker Script and Pre-Read Memo HTML companions.")
    parser.add_argument("--spec", required=True, help="Path to deck_spec.json")
    parser.add_argument("--preview-dir", default=None, help="Directory containing slide_01.png, slide_02.png, ...")
    parser.add_argument("--out-script", default=None, help="Output path for Speaker Script HTML")
    parser.add_argument("--out-memo", default=None, help="Output path for Pre-Read Memo HTML")
    parser.add_argument("--embed-images", action="store_true", help="Base64-embed slide PNGs into standalone HTML")
    args = parser.parse_args(argv)

    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"ERROR: spec file not found: {spec_path}", file=sys.stderr)
        return 2

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    preview_dir = Path(args.preview_dir) if args.preview_dir else None
    out_script = Path(args.out_script) if args.out_script else None
    out_memo = Path(args.out_memo) if args.out_memo else None

    if out_script is None and out_memo is None:
        out_script = spec_path.with_name(f"{spec_path.stem}_speaker_script.html")
        out_memo = spec_path.with_name(f"{spec_path.stem}_preread_memo.html")

    outputs: list[str] = []
    if out_script is not None:
        render_speaker_script_html(spec, out_path=out_script, preview_dir=preview_dir, embed_images=args.embed_images)
        outputs.append(f"script={out_script}")
    if out_memo is not None:
        render_preread_memo_html(spec, out_path=out_memo, preview_dir=preview_dir, embed_images=args.embed_images)
        outputs.append(f"memo={out_memo}")

    print("Exported companions -> " + ", ".join(outputs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
