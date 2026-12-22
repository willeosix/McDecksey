"""End-to-end compilation and validation tests for PowerPoint (.pptx) and Google Slides outputs."""

from __future__ import annotations

import copy
import json
from pathlib import Path

from pptx import Presentation

from mcdecksey.archetypes import SUPPORTED_ARCHETYPES, compile_deck_ir
from mcdecksey.gslides_renderer import render_gslides_cli, render_gslides_rest
from mcdecksey.pptx_renderer import render_pptx
from mcdecksey.tokens import apply_color_overrides, load_tokens
from mcdecksey.validator import validate_deck


def test_showcase_exercises_all_22_archetypes(showcase_spec_path: Path) -> None:
    """The core showcase spec must cover all 22 consulting and business-analysis archetypes."""
    spec = json.loads(showcase_spec_path.read_text(encoding="utf-8"))
    used = {s["archetype"] for s in spec["slides"]}
    pitch_six = {
        "quote_pullout",
        "pricing_tiers",
        "team_grid",
        "logo_traction_wall",
        "product_showcase",
        "closing_cta",
    }
    core_22 = set(SUPPORTED_ARCHETYPES) - pitch_six
    assert core_22.issubset(used), f"Missing core archetypes: {core_22 - used}"


def test_showcase_compiles_and_validates_zero_errors(
    tmp_path: Path,
    tokens_path: Path,
    showcase_spec_path: Path,
) -> None:
    """Compiling the 30-slide showcase must produce valid PPTX, Google Slides REST, and Google Slides CLI outputs."""
    spec = json.loads(showcase_spec_path.read_text(encoding="utf-8"))
    tokens = load_tokens(tokens_path, font_mode="universal")
    deck = compile_deck_ir(spec, tokens)

    pptx_out = tmp_path / "showcase.pptx"
    rest_out = tmp_path / "showcase_rest.json"
    cli_out = tmp_path / "showcase_cli.json"

    render_pptx(deck, pptx_out)
    render_gslides_rest(deck, rest_out)
    render_gslides_cli(deck, cli_out)

    report = validate_deck(
        deck,
        pptx_path=pptx_out,
        gslides_rest_path=rest_out,
        gslides_cli_path=cli_out,
    )
    assert report.passed, f"Validation failed: {report.errors}"
    assert len(report.errors) == 0
    assert len(report.warnings) == 0

    prs = Presentation(str(pptx_out))
    assert len(prs.slides) == len(spec["slides"])
    assert round(prs.slide_width.inches, 3) == 13.333
    assert round(prs.slide_height.inches, 3) == 7.5


def test_gslides_cli_schema_invariants(
    tmp_path: Path,
    tokens_path: Path,
    showcase_spec_path: Path,
) -> None:
    """Verify gslides mutate batch CLI JSON follows live Google Slides CLI invariants."""
    spec = json.loads(showcase_spec_path.read_text(encoding="utf-8"))
    tokens = load_tokens(tokens_path, font_mode="universal")
    deck = compile_deck_ir(spec, tokens)

    cli_out = tmp_path / "cli.json"
    render_gslides_cli(deck, cli_out)
    ops = json.loads(cli_out.read_text(encoding="utf-8"))

    assert isinstance(ops, list) and len(ops) > 0
    for idx, op in enumerate(ops):
        assert "op" in op and isinstance(op["op"], str), f"op[{idx}] missing 'op'"
        assert "command" not in op, f"op[{idx}] uses legacy 'command' key"
        if "slide" in op:
            assert isinstance(op["slide"], str), f"op[{idx}] slide must be string ref ('p' or 'SLIDE_N')"
        if op["op"] == "add-textbox":
            assert op.get("background_color") != "transparent", (
                f"op[{idx}] must omit background_color instead of 'transparent'"
            )
        if op["op"] == "set-table-cell" and not op.get("text"):
            for style_key in ("font_family", "font_size", "bold", "color"):
                assert style_key not in op, f"op[{idx}] empty table cell must not include {style_key}"


def test_custom_palette_and_hex_override_compilation(
    tmp_path: Path,
    tokens_path: Path,
    showcase_spec_path: Path,
) -> None:
    """A subset deck compiled with a domain preset and custom hex overrides must validate cleanly."""
    full_spec = json.loads(showcase_spec_path.read_text(encoding="utf-8"))
    mini_spec = copy.deepcopy(full_spec)
    mini_spec["slides"] = full_spec["slides"][:5]

    tokens = apply_color_overrides(
        load_tokens(tokens_path),
        palette="earth_tones",
        primary_color="#0A2E22",
        accent_color="#059669",
    )
    deck = compile_deck_ir(mini_spec, tokens)
    pptx_out = tmp_path / "earth.pptx"
    rest_out = tmp_path / "earth_rest.json"
    cli_out = tmp_path / "earth_cli.json"

    render_pptx(deck, pptx_out)
    render_gslides_rest(deck, rest_out)
    render_gslides_cli(deck, cli_out)

    report = validate_deck(
        deck,
        pptx_path=pptx_out,
        gslides_rest_path=rest_out,
        gslides_cli_path=cli_out,
    )
    assert report.passed, f"Validation failed: {report.errors}"


def test_bahasa_indonesia_key_takeaways_and_progress_bar(
    tmp_path: Path,
    tokens_path: Path,
) -> None:
    """Verify Bahasa Indonesia chrome (Sumber:), docked KEY TAKEAWAY strip, and bottom progress bar."""
    spec = {
        "meta": {
            "title": "Ekspansi EV Fleet di Jabodetabek",
            "palette": "ocean_blue_serenity",
            "language": "id",
            "sections": ["Executive Summary", "Market Sizing", "Financial Bridge"],
        },
        "slides": [
            {
                "id": "s01_cover",
                "archetype": "cover_dark",
                "content": {
                    "kicker": "KOMITE PENGARAH  |  STRATEGI EV",
                    "title": "Ekspansi 2.500 Unit EV Menurunkan Biaya Operasional 28%",
                    "subtitle": "Rekomendasi Go-to-Market dan EBITDA Bridge FY26-FY28",
                },
            },
            {
                "id": "s02_tam",
                "archetype": "diagram_tam_sam_som",
                "section": "Market Sizing",
                "kicker": "02  |  MARKET SIZING",
                "action_title": "Pasar SOM Jabodetabek mencapai USD 140M dalam 3 tahun",
                "source": "BPS 2025; Riset Internal",
                "key_takeaway": "Fokus awal pada koridor komuter Jabodetabek menangkap 65% potensi SOM dengan CapEx rendah.",
                "content": {
                    "tiers": [
                        {"code": "TAM", "title": "Mobilitas Urban Indonesia", "value": "USD 2.4B", "share": "100%", "formula": "Total belanja komuter"},
                        {"code": "SAM", "title": "Segmen EV Komersial Jawa", "value": "USD 620M", "share": "26%", "formula": "Koridor kota tier-1"},
                        {"code": "SOM", "title": "Target Pangsa Jabodetabek", "value": "USD 140M", "share": "23%", "formula": "2.500 armada aktif"},
                    ]
                },
            },
            {
                "id": "s03_bridge",
                "archetype": "chart_exhibit",
                "section": 2,
                "kicker": "03  |  FINANCIAL BRIDGE",
                "action_title": "Efisiensi baterai dan skala armada mendorong EBITDA positif +USD 4.2M",
                "source": "Model Keuangan Tim",
                "key_takeaways": [
                    "Penghematan energi menyumbang +USD 3.1M.",
                    "Payback period tercapai dalam 18 bulan.",
                ],
                "content": {
                    "exhibit_number": "Exhibit 1",
                    "chart_title": "EBITDA Bridge FY25 ke FY28E (USD M)",
                    "unit_subtitle": "USD juta, proyeksi run-rate",
                    "insight_position": "right",
                    "chart": {
                        "type": "waterfall",
                        "value_prefix": "$",
                        "value_suffix": "M",
                        "decimals": 1,
                        "steps": [
                            {"label": "FY25 Actual", "value": -1.5, "type": "total"},
                            {"label": "Skala Armada", "value": 2.6, "type": "delta"},
                            {"label": "Efisiensi Baterai", "value": 3.1, "type": "delta"},
                            {"label": "FY28E EBITDA", "value": 4.2, "type": "total"},
                        ],
                    },
                    "insights": {
                        "title": "Implikasi CFO",
                        "callout_metric": {"value": "+$5.7M", "label": "Total EBITDA swing"},
                        "bullets": [
                            "CAGR pendapatan mencapai 34% selama 2025-2028.",
                            "ROI proyek melampaui hurdle rate 22%.",
                        ],
                    },
                },
            },
        ],
    }

    tokens = apply_color_overrides(load_tokens(tokens_path), palette="ocean_blue_serenity")
    deck = compile_deck_ir(spec, tokens)
    pptx_out = tmp_path / "id_deck.pptx"
    rest_out = tmp_path / "id_rest.json"
    cli_out = tmp_path / "id_cli.json"

    render_pptx(deck, pptx_out)
    render_gslides_rest(deck, rest_out)
    render_gslides_cli(deck, cli_out)

    report = validate_deck(
        deck,
        pptx_path=pptx_out,
        gslides_rest_path=rest_out,
        gslides_cli_path=cli_out,
    )
    assert report.passed, f"Validation failed: {report.errors}"

    # Verify Bahasa Indonesia "Sumber:" prefix, KEY TAKEAWAY strip, and progress bar segments exist
    s2_ids = {e.id for e in deck.slides[1].elements}
    assert "s02_tam_kt_bg" in s2_ids
    assert "s02_tam_prog_bar_1" in s2_ids
    s2_texts = [
        "".join(r.text for p in e.paragraphs for r in p.runs)
        for e in deck.slides[1].elements
        if hasattr(e, "paragraphs")
    ]
    assert any(t.startswith("Sumber: ") for t in s2_texts)
    assert any("KEY TAKEAWAY" in t for t in s2_texts)
