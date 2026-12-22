#!/usr/bin/env python3
"""McDecksey Corporate Slide Compilation Engine.

Compiles a topic-agnostic deck_spec.json into:
  - Native editable Microsoft PowerPoint (.pptx) on 960x540 pt (16:9 widescreen)
  - Official Google Slides REST API presentations.batchUpdate JSON on 720x405 pt (exact 0.75x)
  - Ready-to-run gslides mutate batch CLI JSON array on 720x405 pt
  - Optional visual QA slide PNGs, labeled thumbnail contact_sheet.png, and repair_packet.json
  - Optional multi-palette visual audition sheet (--audition)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Allow running directly as `python path/to/build_deck.py` from any working directory
_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from mcdecksey.archetypes import compile_deck_ir  # noqa: E402
from mcdecksey.gslides_renderer import render_gslides_cli, render_gslides_rest  # noqa: E402
from mcdecksey.pptx_renderer import render_pptx  # noqa: E402
from mcdecksey.preview import build_contact_sheet, render_pptx_to_pngs, run_style_audition  # noqa: E402
from mcdecksey.tokens import (  # noqa: E402
    apply_color_overrides,
    apply_presentation_modes,
    load_tokens,
    locate_default_tokens_file,
)
from mcdecksey.validator import validate_deck, write_repair_packet  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile a McDecksey deck_spec.json to Microsoft PowerPoint (.pptx) and Google Slides JSON."
    )
    parser.add_argument("--spec", required=True, help="Path to deck_spec.json")
    parser.add_argument(
        "--style-profile",
        default=None,
        help="Named reference style profile in resources/profiles/ (e.g. mckinsey; extensible for bcg, etc.)",
    )
    parser.add_argument(
        "--tokens",
        default=None,
        help="Path to style_tokens.json (auto-locates ../resources/style_tokens.json or ./style_tokens.json if omitted)",
    )
    parser.add_argument("--out-pptx", default=None, help="Output path for native Microsoft PowerPoint .pptx")
    parser.add_argument(
        "--out-gslides",
        default=None,
        help="Output path for Google Slides REST API presentations.batchUpdate JSON (720x405 pt)",
    )
    parser.add_argument(
        "--out-gslides-cli",
        default=None,
        help="Output path for gslides mutate batch CLI JSON array (720x405 pt)",
    )
    parser.add_argument(
        "--delete-default-slide",
        action="store_true",
        help="Append deleteObject('p') to Google Slides REST raw-batch JSON so freshly created decks have no trailing blank slide",
    )
    parser.add_argument(
        "--palette",
        default=None,
        help="Named color preset from My Presentation Designer / Coolors (e.g. ocean_blue_serenity, blue_white_pop_red, bold_vibrant, earth_tones, luxury_gold_navy, watermelon_sorbet, autumn_harvest, java_ocean_breeze, mckinsey_classic)",
    )
    parser.add_argument("--primary-color", default=None, help="Override dark anchor hex (#RRGGBB)")
    parser.add_argument("--accent-color", default=None, help="Override focal accent hex (#RRGGBB)")
    parser.add_argument("--secondary-color", default=None, help="Override secondary accent hex (#RRGGBB)")
    parser.add_argument(
        "--language",
        choices=["en", "id"],
        default=None,
        help="Deck chrome language: en (English) or id (Bahasa Indonesia with English consulting terms)",
    )
    parser.add_argument(
        "--density",
        choices=["reading_first", "speaker_led"],
        default=None,
        help="Density mode: reading_first (default McKinsey consulting density) or speaker_led (larger type, tighter bullet budgets)",
    )
    parser.add_argument(
        "--surface",
        choices=["crisp", "warm_editorial"],
        default=None,
        help="Canvas surface tone: crisp (#FFFFFF default) or warm_editorial (#FBFBFA off-white)",
    )
    parser.add_argument(
        "--font-mode",
        choices=["universal", "brand"],
        default=None,
        help="Font stack: universal (Georgia + Arial) or brand (Bower + McKinsey Sans)",
    )
    parser.add_argument(
        "--workspace",
        default=None,
        help="Persistent deck workspace directory (writes output/deck.pptx, output/gslides_*.json, qa/validation_report.json, qa/repair_packet.json)",
    )
    parser.add_argument(
        "--render-preview",
        default=None,
        help="Export slide PNGs and stitched contact_sheet.png into this directory (requires PowerPoint on Windows or LibreOffice)",
    )
    parser.add_argument(
        "--audition",
        nargs="+",
        default=None,
        help="Render 2 representative slides across 2+ candidate palettes and stitch audition_sheet.png",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Run built-in geometry, math, OOXML, bounds, and anti-overlap validation on PPTX and Google Slides outputs",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    spec_path = Path(args.spec)
    if not spec_path.is_file():
        print(f"ERROR: spec file not found: {spec_path}", file=sys.stderr)
        return 2

    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    meta = spec.get("meta") if isinstance(spec.get("meta"), dict) else {}
    if args.language:
        meta["language"] = args.language
        spec["meta"] = meta

    theme = "modern_16x9"
    font_mode = args.font_mode or str(meta.get("font_mode", "universal"))

    # Resolve optional reference style profile (resources/profiles/<name>.json)
    profile_name = args.style_profile or (str(meta["style_profile"]) if meta.get("style_profile") else None)
    profile_data: dict[str, object] = {}
    profile_tokens_path: Path | None = None
    if profile_name:
        prof_file = _SCRIPT_DIR.parent / "resources" / "profiles" / f"{profile_name.strip().lower()}.json"
        if not prof_file.is_file():
            print(f"ERROR: style profile not found: {prof_file}", file=sys.stderr)
            return 2
        profile_data = json.loads(prof_file.read_text(encoding="utf-8"))
        tf = profile_data.get("tokens_file")
        if isinstance(tf, str) and tf.strip():
            cand = (prof_file.parent / tf).resolve()
            if cand.is_file():
                profile_tokens_path = cand

    palette = args.palette or (str(meta["palette"]) if meta.get("palette") else (str(profile_data["default_palette"]) if profile_data.get("default_palette") else None))
    custom_colors = meta.get("colors") if isinstance(meta.get("colors"), dict) else None
    density_mode = args.density or (str(meta["density_mode"]) if meta.get("density_mode") else (str(profile_data["default_density"]) if profile_data.get("default_density") else None))
    surface_mode = args.surface or (str(meta["surface_mode"]) if meta.get("surface_mode") else (str(profile_data["default_surface"]) if profile_data.get("default_surface") else None))

    tokens_path: Path | None
    if args.tokens:
        tokens_path = Path(args.tokens)
        if not tokens_path.is_file():
            print(f"ERROR: tokens file not found: {tokens_path}", file=sys.stderr)
            return 2
    elif profile_tokens_path is not None:
        tokens_path = profile_tokens_path
    else:
        tokens_path = locate_default_tokens_file(Path(__file__))

    base_tokens = load_tokens(tokens_path=tokens_path, theme=theme, font_mode=font_mode)
    base_tokens = apply_presentation_modes(base_tokens, density_mode=density_mode, surface_mode=surface_mode)

    # Style audition mode: compare candidate palettes visually and exit
    if args.audition:
        aud_dir = Path(args.render_preview) if args.render_preview else (Path(args.workspace) / "qa" / "audition" if args.workspace else spec_path.parent / "audition")
        sheet = run_style_audition(spec, base_tokens, args.audition, aud_dir, base_dir=spec_path.parent)
        print(f"Auditioned {len(args.audition)} palettes -> {sheet}")
        return 0

    tokens = apply_color_overrides(
        base_tokens,
        palette=palette,
        custom_colors=custom_colors,
        primary_color=args.primary_color,
        accent_color=args.accent_color,
        secondary_color=args.secondary_color,
    )
    deck = compile_deck_ir(spec, tokens, base_dir=spec_path.parent)

    workspace_dir = Path(args.workspace) if args.workspace else None
    if workspace_dir:
        (workspace_dir / "output").mkdir(parents=True, exist_ok=True)
        (workspace_dir / "qa").mkdir(parents=True, exist_ok=True)
        out_pptx = Path(args.out_pptx) if args.out_pptx else workspace_dir / "output" / "deck.pptx"
        out_gslides = Path(args.out_gslides) if args.out_gslides else workspace_dir / "output" / "gslides_rest.json"
        out_gslides_cli = Path(args.out_gslides_cli) if args.out_gslides_cli else workspace_dir / "output" / "gslides_cli.json"
    else:
        out_pptx = Path(args.out_pptx) if args.out_pptx else None
        out_gslides = Path(args.out_gslides) if args.out_gslides else None
        out_gslides_cli = Path(args.out_gslides_cli) if args.out_gslides_cli else None
        if out_pptx is None and out_gslides is None and out_gslides_cli is None:
            out_pptx = spec_path.with_suffix(".pptx")

    outputs: list[str] = []
    if out_pptx is not None:
        render_pptx(deck, out_pptx)
        outputs.append(f"pptx={out_pptx}")
    if out_gslides is not None:
        render_gslides_rest(deck, out_gslides, delete_default_slide=args.delete_default_slide)
        outputs.append(f"gslides_rest={out_gslides}")
    if out_gslides_cli is not None:
        render_gslides_cli(deck, out_gslides_cli)
        outputs.append(f"gslides_cli={out_gslides_cli}")

    preview_dir: Path | None = None
    if args.render_preview and out_pptx is not None:
        preview_dir = Path(args.render_preview)
        pngs = render_pptx_to_pngs(out_pptx, preview_dir)
        sheet = build_contact_sheet(pngs, preview_dir / "contact_sheet.png")
        outputs.append(f"contact_sheet={sheet}")

    tokens_label = str(tokens_path) if tokens_path else "built-in defaults"
    print(
        f"Compiled {len(deck.slides)} slides ({theme}, density={tokens.density_mode}, surface={tokens.surface_mode}, font_mode={font_mode}, tokens={tokens_label}) -> "
        + ", ".join(outputs)
    )

    if args.validate or workspace_dir is not None:
        report = validate_deck(
            deck,
            pptx_path=out_pptx,
            gslides_rest_path=out_gslides,
            gslides_cli_path=out_gslides_cli,
        )
        summary = {
            "passed": report.passed,
            "error_count": len(report.errors),
            "warning_count": len(report.warnings),
            "advisory_count": len(report.advisories),
            "stats": report.stats,
        }
        if workspace_dir is not None:
            (workspace_dir / "qa" / "validation_report.json").write_text(
                json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
            )
            write_repair_packet(
                report,
                deck,
                workspace_dir / "qa" / "repair_packet.json",
                preview_dir=preview_dir,
            )
        if report.errors:
            for err in report.errors:
                print(f"  FAIL: {err}", file=sys.stderr)
        if report.warnings:
            for warn in report.warnings:
                print(f"  WARN: {warn}", file=sys.stderr)
        print(f"VALIDATION: {json.dumps(summary)}")
        return 0 if report.passed else 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
