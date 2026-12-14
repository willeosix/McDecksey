#!/usr/bin/env python3
"""McDecksey Corporate Slide Compilation Engine.

Compiles a topic-agnostic deck_spec.json into:
  - Native editable Microsoft PowerPoint (.pptx) on 960x540 pt (16:9 widescreen)
  - Official Google Slides REST API presentations.batchUpdate JSON on 720x405 pt (exact 0.75x)
  - Ready-to-run gslides mutate batch CLI JSON array on 720x405 pt

Usage:
  python build_deck.py --spec deck_spec.json [--tokens style_tokens.json] \
      [--out-pptx deck.pptx] [--out-gslides rest_batch_update.json] \
      [--out-gslides-cli cli_batch.json] [--palette <preset>] \
      [--primary-color #HEX] [--accent-color #HEX] [--secondary-color #HEX] \
      [--font-mode universal|brand] [--validate]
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
from mcdecksey.tokens import apply_color_overrides, load_tokens, locate_default_tokens_file  # noqa: E402
from mcdecksey.validator import validate_deck  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compile a McDecksey deck_spec.json to Microsoft PowerPoint (.pptx) and Google Slides JSON."
    )
    parser.add_argument("--spec", required=True, help="Path to deck_spec.json")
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
        "--font-mode",
        choices=["universal", "brand"],
        default=None,
        help="Font stack: universal (Georgia + Arial) or brand (Bower + McKinsey Sans)",
    )
    parser.add_argument(
        "--validate",
        action="store_true",
        help="Run built-in geometry, bounds, and anti-overlap validation on PPTX and Google Slides outputs",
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
    palette = args.palette or (str(meta["palette"]) if meta.get("palette") else None)
    custom_colors = meta.get("colors") if isinstance(meta.get("colors"), dict) else None

    tokens_path: Path | None
    if args.tokens:
        tokens_path = Path(args.tokens)
        if not tokens_path.is_file():
            print(f"ERROR: tokens file not found: {tokens_path}", file=sys.stderr)
            return 2
    else:
        tokens_path = locate_default_tokens_file(Path(__file__))

    tokens = load_tokens(tokens_path=tokens_path, theme=theme, font_mode=font_mode)
    tokens = apply_color_overrides(
        tokens,
        palette=palette,
        custom_colors=custom_colors,
        primary_color=args.primary_color,
        accent_color=args.accent_color,
        secondary_color=args.secondary_color,
    )
    deck = compile_deck_ir(spec, tokens)

    # Default output if user passed none: write sibling .pptx next to spec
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
        render_gslides_rest(deck, out_gslides)
        outputs.append(f"gslides_rest={out_gslides}")
    if out_gslides_cli is not None:
        render_gslides_cli(deck, out_gslides_cli)
        outputs.append(f"gslides_cli={out_gslides_cli}")

    tokens_label = str(tokens_path) if tokens_path else "built-in defaults"
    print(
        f"Compiled {len(deck.slides)} slides ({theme}, font_mode={font_mode}, tokens={tokens_label}) -> "
        + ", ".join(outputs)
    )

    if args.validate:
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
            "stats": report.stats,
        }
        print(f"VALIDATION: {json.dumps(summary)}")
        if report.warnings:
            for w in report.warnings:
                print(f"  WARN: {w}", file=sys.stderr)
        if not report.passed:
            for e in report.errors:
                print(f"  FAIL: {e}", file=sys.stderr)
            return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
