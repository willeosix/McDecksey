"""Regression tests for P0, P1, and P2 upgrades: pitch archetypes, ImageIR, CSV data_ref, math/OOXML validation, repair packets, contact sheets, and PPTX audit/style extraction."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import jsonschema
from PIL import Image

from mcdecksey.archetypes import SUPPORTED_ARCHETYPES, compile_deck_ir
from mcdecksey.gslides_renderer import render_gslides_cli, render_gslides_rest
from mcdecksey.pptx_renderer import render_pptx
from mcdecksey.preview import build_contact_sheet
from mcdecksey.tokens import apply_color_overrides, apply_presentation_modes, load_tokens
from mcdecksey.validator import validate_deck, write_repair_packet

PITCH_ARCHETYPES = (
    "quote_pullout",
    "pricing_tiers",
    "team_grid",
    "logo_traction_wall",
    "product_showcase",
    "closing_cta",
)


def _make_sample_png(path: Path, color: tuple[int, int, int] = (34, 81, 255)) -> Path:
    im = Image.new("RGB", (320, 180), color)
    im.save(str(path), format="PNG")
    return path


def test_six_pitch_archetypes_image_logo_and_editorial_mode(
    tmp_path: Path,
    tokens_path: Path,
) -> None:
    """All 6 new executive/pitch archetypes + ImageIR + meta.logo + warm_editorial + speaker_led validate cleanly."""
    for arch in PITCH_ARCHETYPES:
        assert arch in SUPPORTED_ARCHETYPES

    logo_png = _make_sample_png(tmp_path / "logo.png", (5, 28, 44))
    prod_png = _make_sample_png(tmp_path / "product.png", (0, 119, 182))

    spec = {
        "meta": {
            "title": "Series B Executive Briefing",
            "palette": "ocean_blue_serenity",
            "surface_mode": "warm_editorial",
            "density_mode": "speaker_led",
            "logo": str(logo_png),
            "sections": ["Customer Proof", "Product", "Pricing", "Traction", "Team"],
        },
        "slides": [
            {
                "id": "s01_quote",
                "archetype": "quote_pullout",
                "section": "Customer Proof",
                "action_title": "Enterprise operators cut dispatch latency by 41% in quarter one",
                "source": "Customer Case Study",
                "content": {
                    "quote": "Deploying the platform across 14 regional hubs eliminated manual routing bottlenecks within six weeks.",
                    "attribution": "Elena Rostova",
                    "role": "VP Operations, NordGrid Logistics",
                    "proof_metric": {"value": "-41%", "label": "Median dispatch latency across 14 hubs"},
                },
            },
            {
                "id": "s02_product",
                "archetype": "product_showcase",
                "section": "Product",
                "action_title": "Unified control plane automates fleet scheduling and margin alerts",
                "source": "Product Telemetry FY25",
                "content": {
                    "image": {"path": str(prod_png), "alt": "Control Plane UI"},
                    "image_caption": "Live fleet dispatch and battery swap scheduler",
                    "features": [
                        {"title": "Predictive Swap Routing", "metric": "-28% cost", "detail": "Batches van routes using live battery decay curves.", "highlight": True},
                        {"title": "Automated Margin Guard", "metric": "Real-time", "detail": "Flags sub-threshold zones before permit renewals."},
                        {"title": "ERP & BI Connectors", "metric": "15 min", "detail": "Zero-code sync to Snowflake, NetSuite, and SAP."},
                    ],
                },
            },
            {
                "id": "s03_pricing",
                "archetype": "pricing_tiers",
                "section": "Pricing",
                "action_title": "Three-tier SaaS packaging anchors enterprise expansion at 128% NDR",
                "source": "Commercial Packaging Guide",
                "content": {
                    "tiers": [
                        {"name": "Core", "price": "$1,500", "period": "/mo", "features": ["Up to 1,000 assets", "Standard telemetry", "Email support"]},
                        {"name": "Enterprise", "price": "$4,800", "period": "/mo", "highlight": True, "badge": "RECOMMENDED", "features": ["Up to 10,000 assets", "Predictive routing", "Dedicated CSM"], "cta": "82% of ARR"},
                        {"name": "Global", "price": "Custom", "period": "annual", "features": ["Unlimited hubs", "SSO & custom SLA", "On-premise VPC"]},
                    ]
                },
            },
            {
                "id": "s04_traction",
                "archetype": "logo_traction_wall",
                "section": "Traction",
                "action_title": "ARR tripled to $18.4M across 42 European infrastructure operators",
                "source": "Audited FY25 Financials",
                "content": {
                    "metrics": [
                        {"value": "$18.4M", "label": "FY25 Ending ARR", "highlight": True},
                        {"value": "128%", "label": "Net Dollar Retention"},
                        {"value": "42", "label": "Enterprise Logos"},
                        {"value": "9 mo", "label": "CAC Payback"},
                    ],
                    "logos": [
                        {"name": "NordGrid", "segment": "Energy"},
                        {"name": "Veloce", "segment": "Mobility"},
                        {"name": "EuroPort", "segment": "Logistics"},
                        {"name": "AlpenRail", "segment": "Transit"},
                        {"name": "RheinFleet", "segment": "Utilities"},
                        {"name": "BalticOps", "segment": "Maritime"},
                    ],
                },
            },
            {
                "id": "s05_team",
                "archetype": "team_grid",
                "section": "Team",
                "action_title": "Founding leadership combines deep logistics and enterprise SaaS exits",
                "source": "Company Bios",
                "content": {
                    "members": [
                        {"name": "Marcus Vance", "role": "CEO & Co-Founder", "highlight": True, "credentials": ["Ex-Partner, Operations Practice", "Scaled EMEA fleet ops to $120M"]},
                        {"name": "Priya Nair", "role": "CTO & Co-Founder", "credentials": ["Former Staff Engineer, Stripe", "PhD Distributed Systems, ETH Zurich"]},
                        {"name": "Lukas Weber", "role": "CFO", "credentials": ["12 yrs SaaS Finance & M&A", "Led Series B-D raises ($180M total)"]},
                    ]
                },
            },
            {
                "id": "s06_closing",
                "archetype": "closing_cta",
                "content": {
                    "kicker": "DECISION ASK  |  SERIES B",
                    "title": "Raising $25M to Scale Across 12 Core European Hubs",
                    "subtitle": "18-month runway to cash-flow breakeven with 42% EBITDA margin target",
                    "next_steps": [
                        {"title": "Data Room Access", "detail": "Audited cohort models and customer references live today."},
                        {"title": "Product Deep Dive", "detail": "45-minute architecture review with CTO."},
                        {"title": "Term Sheet Target", "detail": "Closing syndicate by end of Q3."},
                    ],
                    "contact": "founders@company.example  |  CONFIDENTIAL",
                },
            },
        ],
    }

    tokens = load_tokens(tokens_path)
    tokens = apply_presentation_modes(tokens, density_mode="speaker_led", surface_mode="warm_editorial")
    tokens = apply_color_overrides(tokens, palette="ocean_blue_serenity")
    assert tokens.bg_light == "#FBFBFA"
    assert tokens.density_mode == "speaker_led"

    deck = compile_deck_ir(spec, tokens, base_dir=tmp_path)
    pptx_out = tmp_path / "pitch.pptx"
    rest_out = tmp_path / "pitch_rest.json"
    cli_out = tmp_path / "pitch_cli.json"

    render_pptx(deck, pptx_out)
    render_gslides_rest(deck, rest_out, delete_default_slide=True)
    render_gslides_cli(deck, cli_out)

    report = validate_deck(
        deck,
        pptx_path=pptx_out,
        gslides_rest_path=rest_out,
        gslides_cli_path=cli_out,
    )
    assert report.passed, f"Validation failed: {report.errors}"
    assert report.stats.get("ooxml_xml_parts_checked", 0) >= 7

    # Verify --delete-default-slide appended deleteObject('p')
    rest_payload = json.loads(rest_out.read_text(encoding="utf-8"))
    assert rest_payload["requests"][-1] == {"deleteObject": {"objectId": "p"}}


def test_csv_data_ref_hydration(tmp_path: Path, tokens_path: Path) -> None:
    """Charts and comparison tables can ingest data directly from CSV files via data_ref."""
    wf_csv = tmp_path / "bridge.csv"
    wf_csv.write_text(
        "Step,Value,Type\nFY25 EBITDA,-5.0,total\nExit Losses,3.5,delta\nG&A Cut,2.0,delta\nFY26E EBITDA,0.5,total\n",
        encoding="utf-8",
    )
    tbl_csv = tmp_path / "options.csv"
    tbl_csv.write_text(
        "Option,Impact,Risk\nOption A,+1.2M,High\nOption B,+5.5M,Low\n",
        encoding="utf-8",
    )

    spec = {
        "meta": {"title": "CSV Hydration Test"},
        "slides": [
            {
                "id": "s01_wf",
                "archetype": "chart_exhibit",
                "action_title": "Restructuring bridges EBITDA from -$5.0M to +$0.5M",
                "source": "Finance CSV",
                "content": {
                    "exhibit_number": "Exhibit 1",
                    "chart_title": "EBITDA Bridge",
                    "insight_position": "none",
                    "chart": {"type": "waterfall", "data_ref": {"file": "bridge.csv"}},
                },
            },
            {
                "id": "s02_tbl",
                "archetype": "comparison_table",
                "action_title": "Option B delivers higher EBITDA impact with lower execution risk",
                "source": "Finance CSV",
                "content": {"data_ref": {"file": "options.csv"}},
            },
        ],
    }

    deck = compile_deck_ir(spec, load_tokens(tokens_path), base_dir=tmp_path)
    pptx_out = tmp_path / "csv_test.pptx"
    render_pptx(deck, pptx_out)
    report = validate_deck(deck, pptx_path=pptx_out)
    assert report.passed, f"Validation failed: {report.errors}"


def test_validator_catches_waterfall_math_and_placeholder_leaks(
    tmp_path: Path,
    tokens_path: Path,
) -> None:
    """Validator must fail on unbalanced waterfall bridges and leaked TBD/Lorem ipsum strings, and emit repair_packet.json."""
    bad_spec = {
        "meta": {"title": "Broken Deck"},
        "slides": [
            {
                "id": "s01_bad_wf",
                "archetype": "chart_exhibit",
                "action_title": "TBD headline with broken bridge math",
                "content": {
                    "exhibit_number": "Exhibit 1",
                    "chart_title": "Broken Bridge",
                    "insight_position": "none",
                    "chart": {
                        "type": "waterfall",
                        "steps": [
                            {"label": "Start", "value": -10.0, "type": "total"},
                            {"label": "Fix", "value": 4.0, "type": "delta"},
                            {"label": "End", "value": 2.0, "type": "total"},
                        ],
                    },
                },
            }
        ],
    }

    deck = compile_deck_ir(bad_spec, load_tokens(tokens_path))
    report = validate_deck(deck)
    assert not report.passed
    assert any("placeholder text detected" in e for e in report.errors)
    assert any("waterfall step[2]" in e for e in report.errors)

    rp_path = write_repair_packet(report, deck, tmp_path / "repair_packet.json")
    packet = json.loads(rp_path.read_text(encoding="utf-8"))
    assert packet["passed"] is False
    assert packet["error_count"] >= 2
    assert packet["items"][0]["slide_id"] == "s01_bad_wf"


def test_contact_sheet_and_inspect_deck_cli(
    tmp_path: Path,
    tokens_path: Path,
    skill_dir: Path,
    schema_path: Path,
) -> None:
    """Verify build_contact_sheet stitches PNGs and inspect_deck.py audit + extract-style work end-to-end."""
    p1 = _make_sample_png(tmp_path / "slide_01.png", (5, 28, 44))
    p2 = _make_sample_png(tmp_path / "slide_02.png", (34, 81, 255))
    sheet = build_contact_sheet([p1, p2], tmp_path / "contact_sheet.png", cols=2)
    assert sheet.is_file()
    with Image.open(sheet) as im:
        assert im.width > 1200 and im.height > 360

    # Build a 1-slide PPTX and run inspect_deck.py audit & extract-style
    spec = {
        "meta": {"title": "Audit Target"},
        "slides": [
            {
                "id": "s01",
                "archetype": "cover_dark",
                "content": {"title": "Audit Target Deck", "subtitle": "Clean executive brief"},
            }
        ],
    }
    deck = compile_deck_ir(spec, load_tokens(tokens_path))
    pptx_file = tmp_path / "audit_target.pptx"
    render_pptx(deck, pptx_file)

    audit_json = tmp_path / "audit.json"
    proc_a = subprocess.run(
        [sys.executable, str(skill_dir / "scripts" / "inspect_deck.py"), "audit", "--input", str(pptx_file), "--output", str(audit_json)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_a.returncode == 0, proc_a.stderr
    audit_data = json.loads(audit_json.read_text(encoding="utf-8"))
    assert audit_data["slide_count"] == 1
    assert audit_data["dimensions_in"]["is_16x9"] is True

    extracted_json = tmp_path / "extracted_pptx_tokens.json"
    proc_e = subprocess.run(
        [sys.executable, str(skill_dir / "scripts" / "inspect_deck.py"), "extract-style", "--input", str(pptx_file), "--output", str(extracted_json)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_e.returncode == 0, proc_e.stderr
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=json.loads(extracted_json.read_text(encoding="utf-8")), schema=schema)
