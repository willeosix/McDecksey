"""Regression tests for design tokens, schema compliance, 16:9 invariants, and color presets."""

from __future__ import annotations

import json
from pathlib import Path

import jsonschema
import pytest

from mcdecksey.tokens import COLOR_PRESETS, apply_color_overrides, load_tokens


def test_root_and_skill_resources_are_synced(repo_root: Path, skill_dir: Path) -> None:
    """Root style_tokens.json and slide_rules.md must stay byte-identical to .agents/skills/mcdecksey/resources/."""
    for fname in ("style_tokens.json", "slide_rules.md"):
        root_file = repo_root / fname
        skill_file = skill_dir / "resources" / fname
        assert root_file.exists(), f"Missing {root_file}"
        assert skill_file.exists(), f"Missing {skill_file}"
        assert root_file.read_bytes() == skill_file.read_bytes(), f"{fname} drifted between root and skill resources"


def test_style_tokens_validates_against_schema(tokens_path: Path, schema_path: Path) -> None:
    """style_tokens.json must pass Draft 2020-12 JSON Schema validation."""
    tokens_data = json.loads(tokens_path.read_text(encoding="utf-8"))
    schema_data = json.loads(schema_path.read_text(encoding="utf-8"))
    jsonschema.validate(instance=tokens_data, schema=schema_data)


def test_16x9_only_invariant(tokens_path: Path) -> None:
    """4:3 themes are removed; only 16:9 (960x540 PPTX / 720x405 GSlides) is supported."""
    tokens_data = json.loads(tokens_path.read_text(encoding="utf-8"))
    canvas = tokens_data["canvas"]
    assert canvas["widescreen_16x9"]["width_pt"] == 960.0
    assert canvas["widescreen_16x9"]["height_pt"] == 540.0
    assert canvas["google_slides_16x9"]["width_pt"] == 720
    assert canvas["google_slides_16x9"]["height_pt"] == 405
    assert "classic_4x3" not in json.dumps(tokens_data)

    tokens = load_tokens(tokens_path)
    assert tokens.width_pt == 960.0
    assert tokens.height_pt == 540.0
    assert tokens.gslides_width_pt == 720.0
    assert tokens.gslides_height_pt == 405.0


@pytest.mark.parametrize("preset_name", sorted(COLOR_PRESETS.keys()))
def test_all_color_presets_apply_cleanly(tokens_path: Path, preset_name: str) -> None:
    """Every registered color preset must apply valid 6-digit hex overrides."""
    base = load_tokens(tokens_path)
    themed = apply_color_overrides(base, palette=preset_name)
    preset = COLOR_PRESETS[preset_name]
    assert themed.bg_dark == preset["dark_anchor"]
    assert themed.accent_blue == preset["focal_accent"]
    assert themed.accent_cyan == preset["secondary_accent"]


def test_custom_hex_overrides_propagate(tokens_path: Path) -> None:
    """Custom hex overrides should update dark_anchor, focal_accent, secondary_accent, and derived tints."""
    base = load_tokens(tokens_path)
    orig_tint = base.surface_tint
    custom = apply_color_overrides(
        base,
        primary_color="#2D0A16",
        accent_color="#BE123C",
        secondary_color="#D97706",
    )
    assert custom.bg_dark == "#2D0A16"
    assert custom.accent_blue == "#BE123C"
    assert custom.accent_cyan == "#D97706"
    assert custom.surface_tint != orig_tint
