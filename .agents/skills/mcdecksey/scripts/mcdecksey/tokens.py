"""Design token loading, theme geometry, color helpers, and typography stacks."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HEX_RE = re.compile(r"^#?[0-9A-Fa-f]{6}$")

DEFAULT_TOKENS: dict[str, Any] = {
    "meta": {
        "name": "McDecksey Corporate Consulting Design System",
        "version": "1.0.0",
    },
    "canvas": {
        "default_theme": "modern_16x9",
        "widescreen_16x9": {
            "width_in": 13.333333,
            "height_in": 7.5,
            "width_pt": 960.0,
            "height_pt": 540.0,
        },
        "google_slides_16x9": {
            "width_pt": 720.0,
            "height_pt": 405.0,
            "scale_from_pptx_16x9": 0.75,
        },
    },
    "colors": {
        "backgrounds": {
            "canvas_light": "#FFFFFF",
            "canvas_dark": "#051C2C",
            "surface_subtle": "#F4F6F9",
            "surface_tint": "#EEF4FF",
            "surface_muted": "#E8EDF2",
            "surface_dark_alt": "#0A2540",
        },
        "text": {
            "primary": "#051C2C",
            "body": "#1F2937",
            "secondary": "#4B5563",
            "muted": "#6B7280",
            "inverse": "#FFFFFF",
            "inverse_muted": "#C5CED8",
        },
        "accents": {
            "electric_blue": "#2251FF",
            "deep_navy": "#051C2C",
            "royal_blue": "#0A3161",
            "mid_blue": "#1642B8",
            "cyan": "#00A9F4",
            "teal": "#0F766E",
            "positive": "#0F766E",
            "positive_bg": "#E6F4F1",
            "negative": "#C0392B",
            "negative_bg": "#FDECEC",
            "warning": "#B45309",
            "warning_bg": "#FEF3C7",
            "neutral_bg": "#E5E7EB",
        },
        "borders_and_rules": {
            "header_divider": "#051C2C",
            "subtle_rule": "#D0D7DE",
            "gridline": "#E2E8F0",
            "axis_line": "#64748B",
            "card_border": "#D0D7DE",
        },
        "chart_palettes": {
            "focal_primary": "#2251FF",
            "focal_navy": "#051C2C",
            "focal_cyan": "#00A9F4",
            "muted_baseline": "#C5CED8",
            "muted_secondary": "#94A3B8",
            "sequential": [
                "#051C2C",
                "#0A3161",
                "#1642B8",
                "#2251FF",
                "#00A9F4",
                "#7DD3FC",
            ],
            "categorical": [
                "#051C2C",
                "#2251FF",
                "#00A9F4",
                "#64748B",
                "#94A3B8",
                "#C5CED8",
            ],
            "positive_negative_bridge": {
                "total": "#051C2C",
                "subtotal": "#0A3161",
                "positive": "#2251FF",
                "negative": "#C0392B",
                "connector": "#94A3B8",
            },
        },
        "table_fills": {
            "header_dark": "#051C2C",
            "header_light": "#FFFFFF",
            "row_alt": "#F8FAFC",
            "highlight_col": "#EEF4FF",
            "highlight_row": "#EEF4FF",
        },
    },
    "typography": {
        "font_stacks": {
            "universal_fallback": {
                "display": "Georgia",
                "body": "Arial",
            },
            "brand_primary": {
                "display": "Bower",
                "body": "McKinsey Sans",
            },
        },
        "sizes_pt": {
            "cover_title": 38.0,
            "cover_subtitle": 16.0,
            "eyebrow_kicker": 9.5,
            "action_title": 21.0,
            "action_title_min": 15.0,
            "subtitle_lead": 11.5,
            "section_header": 13.0,
            "body_primary": 11.0,
            "body_secondary": 9.5,
            "kpi_hero_number": 38.0,
            "kpi_label": 11.0,
            "chart_title": 13.0,
            "chart_subtitle_unit": 9.5,
            "chart_axis_label": 9.0,
            "chart_data_label": 9.0,
            "table_header": 9.5,
            "table_cell": 9.0,
            "diagram_node_title": 10.5,
            "diagram_node_body": 8.5,
            "footnote_source": 8.0,
            "slide_number": 8.5,
        },
    },
    "strokes_and_rules": {
        "header_divider_pt": 0.75,
        "table_row_pt": 0.5,
        "table_header_bottom_pt": 1.5,
        "card_border_pt": 0.75,
        "accent_bar_pt": 3.0,
        "chart_line_pt": 2.25,
        "connector_pt": 1.0,
    },
}

COLOR_PRESETS: dict[str, dict[str, Any]] = {
    "mckinsey_classic": {
        "dark_anchor": "#051C2C",
        "focal_accent": "#2251FF",
        "secondary_accent": "#00A9F4",
        "positive": "#0F766E",
        "negative": "#C0392B",
        "warning": "#B45309",
    },
    # --- My Presentation Designer: Top 10 Colour Schemes ---
    "bold_vibrant": {
        "dark_anchor": "#0A2540",
        "focal_accent": "#007BFF",
        "secondary_accent": "#FF6F00",
        "positive": "#0F766E",
        "negative": "#DC2626",
        "warning": "#D97706",
    },
    "minimalist_monochrome": {
        "dark_anchor": "#222222",
        "focal_accent": "#555555",
        "secondary_accent": "#888888",
        "positive": "#0F766E",
        "negative": "#B91C1C",
        "warning": "#B45309",
    },
    "blue_white_pop_red": {
        "dark_anchor": "#002B5B",
        "focal_accent": "#E63946",
        "secondary_accent": "#3FA9F5",
        "positive": "#0F766E",
        "negative": "#E63946",
        "warning": "#D97706",
    },
    "soft_pastels": {
        "dark_anchor": "#2D3A3A",
        "focal_accent": "#5E9E89",
        "secondary_accent": "#C285A8",
        "positive": "#2F855A",
        "negative": "#C53030",
        "warning": "#C05621",
    },
    "earth_tones": {
        "dark_anchor": "#2E4600",
        "focal_accent": "#486B00",
        "secondary_accent": "#7D4427",
        "positive": "#486B00",
        "negative": "#B91C1C",
        "warning": "#7D4427",
    },
    "black_yellow_impact": {
        "dark_anchor": "#000000",
        "focal_accent": "#B89500",
        "secondary_accent": "#FFD60A",
        "positive": "#0F766E",
        "negative": "#DC2626",
        "warning": "#D97706",
    },
    "ocean_blues_greens": {
        "dark_anchor": "#004D4D",
        "focal_accent": "#007F7F",
        "secondary_accent": "#00CED1",
        "positive": "#007F7F",
        "negative": "#C0392B",
        "warning": "#D97706",
    },
    "luxury_gold_navy": {
        "dark_anchor": "#0A1172",
        "focal_accent": "#B8860B",
        "secondary_accent": "#FFD700",
        "positive": "#0F766E",
        "negative": "#B91C1C",
        "warning": "#B8860B",
    },
    "modern_gradient": {
        "dark_anchor": "#4B0082",
        "focal_accent": "#9400D3",
        "secondary_accent": "#FF007F",
        "positive": "#0F766E",
        "negative": "#E11D48",
        "warning": "#D97706",
    },
    "neutral_bold_accent": {
        "dark_anchor": "#333333",
        "focal_accent": "#FF5733",
        "secondary_accent": "#666666",
        "positive": "#0F766E",
        "negative": "#DC2626",
        "warning": "#D97706",
    },
    # --- Coolors: Popular PowerPoint Palettes ---
    "ocean_blue_serenity": {
        "dark_anchor": "#03045E",
        "focal_accent": "#0077B6",
        "secondary_accent": "#00B4D8",
        "positive": "#0F766E",
        "negative": "#C0392B",
        "warning": "#D97706",
    },
    "watermelon_sorbet": {
        "dark_anchor": "#073B4C",
        "focal_accent": "#118AB2",
        "secondary_accent": "#EF476F",
        "positive": "#06D6A0",
        "negative": "#EF476F",
        "warning": "#D97706",
    },
    "autumn_harvest": {
        "dark_anchor": "#202C39",
        "focal_accent": "#D87236",
        "secondary_accent": "#F29559",
        "positive": "#0F766E",
        "negative": "#C0392B",
        "warning": "#D97706",
    },
    "mint_chocolate": {
        "dark_anchor": "#414535",
        "focal_accent": "#618985",
        "secondary_accent": "#C19875",
        "positive": "#4A7C59",
        "negative": "#B91C1C",
        "warning": "#B45309",
    },
    "oceanic_blue_symphony": {
        "dark_anchor": "#21295C",
        "focal_accent": "#1C77C3",
        "secondary_accent": "#397F7F",
        "positive": "#397F7F",
        "negative": "#C0392B",
        "warning": "#D97706",
    },
    "monochrome_chic_bliss": {
        "dark_anchor": "#251F1B",
        "focal_accent": "#EB5757",
        "secondary_accent": "#F28D5A",
        "positive": "#0F766E",
        "negative": "#EB5757",
        "warning": "#D97706",
    },
    "retro_lizard_groove": {
        "dark_anchor": "#75485E",
        "focal_accent": "#007EA7",
        "secondary_accent": "#ED7D31",
        "positive": "#469D49",
        "negative": "#C0392B",
        "warning": "#ED7D31",
    },
    "java_ocean_breeze": {
        "dark_anchor": "#001B2E",
        "focal_accent": "#0F8B8D",
        "secondary_accent": "#E49273",
        "positive": "#0F8B8D",
        "negative": "#C0392B",
        "warning": "#D97706",
    },
}

PRESET_DESCRIPTIONS: dict[str, tuple[str, str]] = {
    "mckinsey_classic": ("McKinsey Classic", "Deep navy anchor with electric blue focal highlight and cyan secondary accent."),
    "bold_vibrant": ("Bold & Vibrant", "Electric blue, bright orange, and lemon yellow energy for pitches and startups (My Presentation Designer)."),
    "minimalist_monochrome": ("Minimalist Monochrome", "Charcoal black and steel grey restraint for corporate and data-heavy decks (My Presentation Designer)."),
    "blue_white_pop_red": ("Blue & White with Pop of Red", "Authoritative navy with sky blue and bright red focal callouts (My Presentation Designer)."),
    "soft_pastels": ("Soft Pastels", "Approachable mint, coral, and lavender tones anchored by dark charcoal text (My Presentation Designer)."),
    "earth_tones": ("Earth Tones", "Deep forest green, olive, and warm brown for sustainability and organic themes (My Presentation Designer)."),
    "black_yellow_impact": ("High-Contrast Black & Yellow", "Jet black anchor with high-visibility gold/yellow accent for urgent impact (My Presentation Designer)."),
    "ocean_blues_greens": ("Ocean-Inspired Blues & Greens", "Deep teal and aqua blue clarity for tech, science, and environment decks (My Presentation Designer)."),
    "luxury_gold_navy": ("Luxury Gold & Deep Blue", "Royal navy paired with metallic gold for prestigious corporate briefings (My Presentation Designer)."),
    "modern_gradient": ("Modern Gradient", "Indigo, electric purple, and hot pink palette for tech-forward product launches (My Presentation Designer)."),
    "neutral_bold_accent": ("Neutral with Bold Accent", "Balanced charcoal grey and light neutral surface with a vibrant orange focal pop (My Presentation Designer)."),
    "ocean_blue_serenity": ("Ocean Blue Serenity", "Deep midnight navy to sky-cyan monochromatic consulting scale (Coolors Popular PowerPoint)."),
    "watermelon_sorbet": ("Watermelon Sorbet", "Deep petrol anchor with cerulean blue, coral-pink, and emerald accents (Coolors Popular PowerPoint)."),
    "autumn_harvest": ("Autumn Harvest", "Dark slate anchor with warm terracotta orange and muted olive accents (Coolors Popular PowerPoint)."),
    "mint_chocolate": ("Mint Chocolate", "Organic olive-charcoal anchor with muted teal-sage and warm tan accents (Coolors Popular PowerPoint)."),
    "oceanic_blue_symphony": ("Oceanic Blue Symphony", "Deep indigo-navy with vivid cobalt and balanced teal-sage accents (Coolors Popular PowerPoint)."),
    "monochrome_chic_bliss": ("Monochrome Chic Bliss", "Warm charcoal base with coral-red and warm apricot focal highlights (Coolors Popular PowerPoint)."),
    "retro_lizard_groove": ("Retro Lizard Groove", "Plum and cerulean blue anchors paired with crisp orange and green accents (Coolors Popular PowerPoint)."),
    "java_ocean_breeze": ("Java Ocean Breeze", "Deep navy-black anchor with crisp teal focal accent and warm peach-coral secondary (Coolors Popular PowerPoint)."),
}


def build_color_presets_catalog(
    classic_dark: str = "#051C2C",
    classic_focal: str = "#2251FF",
    classic_secondary: str = "#00A9F4",
) -> dict[str, dict[str, Any]]:
    """Build schema-compliant color_presets dictionary for style_tokens.json."""
    catalog: dict[str, dict[str, Any]] = {}
    for key, spec in COLOR_PRESETS.items():
        dark = classic_dark if key == "mckinsey_classic" else spec["dark_anchor"]
        focal = classic_focal if key == "mckinsey_classic" else spec["focal_accent"]
        sec = classic_secondary if key == "mckinsey_classic" else spec["secondary_accent"]
        label, desc = PRESET_DESCRIPTIONS.get(key, (key.replace("_", " ").title(), "Custom curated consulting palette."))
        on_dark = blend_hex(sec, "#FFFFFF", 0.45) if relative_luminance(sec) < 0.35 else sec
        catalog[key] = {
            "label": label,
            "description": desc,
            "dark_anchor": dark,
            "focal_accent": focal,
            "secondary_accent": sec,
            "positive": spec["positive"],
            "negative": spec["negative"],
            "warning": spec["warning"],
            "surface_tint": blend_hex(focal, "#FFFFFF", 0.90),
            "table_highlight": blend_hex(focal, "#FFFFFF", 0.85),
            "on_dark_accent": on_dark,
            "neutral_muted": "#C5CED8",
            "neutral_light": "#E2E8F0",
            "chart_sequential": [
                dark,
                blend_hex(dark, focal, 0.35),
                blend_hex(dark, focal, 0.70),
                focal,
                sec,
                on_dark,
            ],
        }
    return catalog


def blend_hex(hex_a: str, hex_b: str, weight_b: float) -> str:
    """Linearly blend two #RRGGBB colors; weight_b=0 returns hex_a, 1 returns hex_b."""
    w = max(0.0, min(1.0, float(weight_b)))
    r1, g1, b1 = hex_to_rgb_tuple(hex_a)
    r2, g2, b2 = hex_to_rgb_tuple(hex_b)
    r = int(round(r1 * (1.0 - w) + r2 * w))
    g = int(round(g1 * (1.0 - w) + g2 * w))
    b = int(round(b1 * (1.0 - w) + b2 * w))
    return f"#{r:02X}{g:02X}{b:02X}"


def normalize_hex(value: str, fallback: str = "#051C2C") -> str:
    """Return an uppercase #RRGGBB hex string."""
    if not isinstance(value, str):
        return fallback
    cleaned = value.strip()
    if HEX_RE.match(cleaned):
        if not cleaned.startswith("#"):
            cleaned = f"#{cleaned}"
        return cleaned.upper()
    return fallback


def hex_to_rgb_tuple(hex_color: str) -> tuple[int, int, int]:
    """Convert #RRGGBB to (R, G, B) integers in 0..255."""
    h = normalize_hex(hex_color).lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def hex_to_rgb_float(hex_color: str) -> dict[str, float]:
    """Convert #RRGGBB to Google Slides API rgbColor dict with floats in 0..1."""
    r, g, b = hex_to_rgb_tuple(hex_color)
    return {
        "red": round(r / 255.0, 4),
        "green": round(g / 255.0, 4),
        "blue": round(b / 255.0, 4),
    }


def relative_luminance(hex_color: str) -> float:
    """Return WCAG relative luminance (0=black, 1=white)."""
    r, g, b = hex_to_rgb_tuple(hex_color)
    channels = []
    for c in (r, g, b):
        s = c / 255.0
        channels.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast_text_color(bg_hex: str, light_text: str = "#FFFFFF", dark_text: str = "#051C2C") -> str:
    """Pick readable foreground color for a given background hex."""
    return dark_text if relative_luminance(bg_hex) > 0.38 else light_text


def _first_hex(obj: Any, keys: list[str], fallback: str) -> str:
    """Recursively probe a dict for the first valid hex value matching keys."""
    if not isinstance(obj, dict):
        return fallback
    for k in keys:
        val = obj.get(k)
        if isinstance(val, str) and HEX_RE.match(val.strip()):
            return normalize_hex(val)
        if isinstance(val, dict):
            for subk in ("hex", "value", "color", "primary"):
                sv = val.get(subk)
                if isinstance(sv, str) and HEX_RE.match(sv.strip()):
                    return normalize_hex(sv)
    return fallback


def _first_hex_list(obj: Any, keys: list[str], fallback: list[str]) -> list[str]:
    """Extract a list of valid hex strings from a token dict."""
    if not isinstance(obj, dict):
        return list(fallback)
    for k in keys:
        val = obj.get(k)
        if isinstance(val, list):
            parsed = [normalize_hex(x) for x in val if isinstance(x, str) and HEX_RE.match(x.strip())]
            if parsed:
                return parsed
    return list(fallback)


@dataclass
class DesignTokens:
    """Resolved design tokens ready for layout and rendering."""

    theme: str = "modern_16x9"
    font_mode: str = "universal"
    density_mode: str = "reading_first"  # reading_first (default McKinsey) | speaker_led
    surface_mode: str = "crisp"  # crisp (#FFFFFF default) | warm_editorial (#FBFBFA)
    width_pt: float = 960.0
    height_pt: float = 540.0
    gslides_width_pt: float = 720.0
    gslides_height_pt: float = 405.0

    # Fonts
    display_font: str = "Georgia"
    body_font: str = "Arial"

    # Colors
    bg_light: str = "#FFFFFF"
    bg_dark: str = "#051C2C"
    surface_subtle: str = "#F4F6F9"
    surface_tint: str = "#EEF4FF"
    surface_muted: str = "#E8EDF2"
    surface_dark_alt: str = "#0A2540"

    text_primary: str = "#051C2C"
    text_body: str = "#1F2937"
    text_secondary: str = "#4B5563"
    text_muted: str = "#6B7280"
    text_inverse: str = "#FFFFFF"
    text_inverse_muted: str = "#C5CED8"

    accent_blue: str = "#2251FF"
    accent_navy: str = "#051C2C"
    accent_royal: str = "#0A3161"
    accent_mid_blue: str = "#1642B8"
    accent_cyan: str = "#00A9F4"
    accent_teal: str = "#0F766E"
    accent_on_dark: str = "#7DD3FC"

    positive: str = "#0F766E"
    positive_bg: str = "#E6F4F1"
    negative: str = "#C0392B"
    negative_bg: str = "#FDECEC"
    warning: str = "#B45309"
    warning_bg: str = "#FEF3C7"
    neutral_bg: str = "#E5E7EB"

    rule_header: str = "#051C2C"
    rule_subtle: str = "#D0D7DE"
    rule_gridline: str = "#E2E8F0"
    rule_axis: str = "#64748B"
    card_border: str = "#D0D7DE"

    chart_focal: str = "#2251FF"
    chart_navy: str = "#051C2C"
    chart_cyan: str = "#00A9F4"
    chart_muted: str = "#C5CED8"
    chart_muted_2: str = "#94A3B8"
    chart_sequential: list[str] = field(
        default_factory=lambda: ["#051C2C", "#0A3161", "#1642B8", "#2251FF", "#00A9F4", "#7DD3FC"]
    )
    chart_categorical: list[str] = field(
        default_factory=lambda: ["#051C2C", "#2251FF", "#00A9F4", "#64748B", "#94A3B8", "#C5CED8"]
    )
    wf_total: str = "#051C2C"
    wf_subtotal: str = "#0A3161"
    wf_positive: str = "#2251FF"
    wf_negative: str = "#C0392B"
    wf_connector: str = "#94A3B8"

    table_header_dark: str = "#051C2C"
    table_header_light: str = "#FFFFFF"
    table_row_alt: str = "#F8FAFC"
    table_highlight: str = "#EEF4FF"

    # Strokes
    header_divider_pt: float = 0.75
    table_row_pt: float = 0.5
    table_header_bottom_pt: float = 1.5
    card_border_pt: float = 0.75
    accent_bar_pt: float = 3.0
    chart_line_pt: float = 2.25
    connector_pt: float = 1.0

    # Sizes
    sizes: dict[str, float] = field(default_factory=lambda: dict(DEFAULT_TOKENS["typography"]["sizes_pt"]))
    raw: dict[str, Any] = field(default_factory=dict)

    def resolve_color(self, value: str | None, fallback: str | None = None) -> str:
        """Resolve a semantic token name or hex string into #RRGGBB."""
        fb = fallback or self.accent_blue
        if not value:
            return fb
        if HEX_RE.match(value.strip()):
            return normalize_hex(value)
        key = value.strip().lower().replace("-", "_")
        mapping = {
            "accent": self.accent_blue,
            "blue": self.accent_blue,
            "electric_blue": self.accent_blue,
            "focal": self.chart_focal,
            "navy": self.accent_navy,
            "deep_navy": self.accent_navy,
            "royal": self.accent_royal,
            "royal_blue": self.accent_royal,
            "mid_blue": self.accent_mid_blue,
            "cyan": self.accent_cyan,
            "teal": self.accent_teal,
            "positive": self.positive,
            "green": self.positive,
            "negative": self.negative,
            "red": self.negative,
            "warning": self.warning,
            "amber": self.warning,
            "muted": self.chart_muted,
            "gray": self.chart_muted_2,
            "grey": self.chart_muted_2,
            "slate": self.text_secondary,
            "dark": self.bg_dark,
            "light": self.bg_light,
            "white": "#FFFFFF",
            "subtle": self.surface_subtle,
            "tint": self.surface_tint,
        }
        return mapping.get(key, fb)

    def gslides_scale(self) -> tuple[float, float, float]:
        """Return (scale_x, scale_y, font_scale) mapping PowerPoint pt -> Google Slides 720x405 pt."""
        if abs(self.width_pt - 960.0) < 1e-3 and abs(self.height_pt - 540.0) < 1e-3:
            return (0.75, 0.75, 0.75)
        sx = self.gslides_width_pt / self.width_pt
        sy = self.gslides_height_pt / self.height_pt
        fs = min(sx, sy)
        return (sx, sy, fs)


def locate_default_tokens_file(script_path: Path) -> Path | None:
    """Auto-locate ../resources/style_tokens.json or ./style_tokens.json."""
    candidates = [
        script_path.resolve().parent.parent / "resources" / "style_tokens.json",
        Path.cwd() / "style_tokens.json",
        script_path.resolve().parent / "style_tokens.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def load_tokens(
    tokens_path: str | Path | None = None,
    theme: str = "modern_16x9",
    font_mode: str = "universal",
) -> DesignTokens:
    """Load design tokens JSON (if available) and merge with canonical defaults."""
    raw: dict[str, Any] = {}
    if tokens_path is not None:
        p = Path(tokens_path)
        if p.is_file():
            raw = json.loads(p.read_text(encoding="utf-8"))

    t = DesignTokens(theme=theme, font_mode=font_mode, raw=raw)

    # Theme canvas dimensions (16:9 widescreen only)
    t.theme = "modern_16x9"
    t.width_pt = 960.0
    t.height_pt = 540.0

    # Fonts
    font_stacks = raw.get("typography", {}).get("font_stacks", {})
    if font_mode == "brand":
        brand = font_stacks.get("brand_primary", {})
        t.display_font = brand.get("display") or brand.get("display_serif") or "Bower"
        t.body_font = brand.get("body") or brand.get("body_sans") or "McKinsey Sans"
    else:
        univ = font_stacks.get("universal_fallback", {})
        t.display_font = univ.get("display") or univ.get("display_serif") or "Georgia"
        t.body_font = univ.get("body") or univ.get("body_sans") or "Arial"

    # Colors from loaded tokens (gracefully supporting varied schema field names)
    colors = raw.get("colors", {})
    bgs = colors.get("backgrounds", {})
    txt = colors.get("text", {})
    acc = colors.get("accents", {})
    pal = colors.get("chart_palettes", {})
    rules = colors.get("borders_and_rules", {}) or pal.get("borders_and_rules", {})
    tfill = colors.get("table_fills", {}) or pal.get("table_fills", {})

    t.bg_light = _first_hex(bgs, ["canvas_light", "light", "white", "primary"], t.bg_light)
    t.bg_dark = _first_hex(bgs, ["canvas_dark", "dark", "navy", "section_divider_bg"], t.bg_dark)
    t.surface_subtle = _first_hex(bgs, ["card_bg", "surface_subtle", "subtle", "light_gray"], t.surface_subtle)
    t.surface_tint = _first_hex(bgs, ["callout_bg", "surface_tint", "accent_tint", "highlight_tint"], t.surface_tint)

    t.text_primary = _first_hex(txt, ["primary", "heading", "navy", "dark"], t.text_primary)
    t.text_body = _first_hex(txt, ["body", "primary_body", "dark_gray"], t.text_body)
    t.text_secondary = _first_hex(txt, ["secondary", "subtitle", "muted_dark"], t.text_secondary)
    t.text_muted = _first_hex(txt, ["muted", "footnote", "caption"], t.text_muted)
    t.text_inverse = _first_hex(txt, ["on_dark", "inverse", "white"], t.text_inverse)
    t.text_inverse_muted = _first_hex(txt, ["on_dark_muted", "inverse_muted", "on_dark_secondary"], t.text_inverse_muted)

    t.accent_blue = _first_hex(acc, ["electric_blue", "bright_blue", "primary", "focal_blue", "accent"], t.accent_blue)
    t.accent_navy = _first_hex(acc, ["deep_navy", "navy", "dark_navy"], t.accent_navy)
    t.accent_royal = _first_hex(acc, ["royal_blue", "navy_mid"], t.accent_royal)
    t.accent_cyan = _first_hex(acc, ["cyan", "bright_cyan", "secondary_accent"], t.accent_cyan)
    t.positive = _first_hex(acc, ["positive", "teal", "green"], t.positive)
    t.negative = _first_hex(acc, ["negative", "red", "alert"], t.negative)
    t.warning = _first_hex(acc, ["warning", "amber"], t.warning)

    t.rule_header = _first_hex(rules, ["table_header_rule", "header_divider", "header_rule", "divider"], t.rule_header)
    t.rule_subtle = _first_hex(rules, ["card_border", "table_row_rule", "subtle_rule", "border"], t.rule_subtle)
    t.rule_gridline = _first_hex(rules, ["gridline", "chart_gridline"], t.rule_gridline)
    t.rule_axis = _first_hex(rules, ["axis_line", "axis"], t.rule_axis)
    t.card_border = _first_hex(rules, ["card_border", "subtle_rule", "border"], t.card_border)

    focal_vs_muted = pal.get("focal_vs_muted", {}) if isinstance(pal, dict) else {}
    t.chart_focal = _first_hex(focal_vs_muted, ["focal_primary", "focal", "primary_focal", "highlight"], _first_hex(pal, ["focal_primary"], t.chart_focal))
    t.chart_navy = _first_hex(focal_vs_muted, ["focal_secondary"], t.chart_navy)
    t.chart_muted = _first_hex(focal_vs_muted, ["muted_primary", "muted", "baseline", "context"], _first_hex(pal, ["muted_baseline"], t.chart_muted))
    t.chart_muted_2 = _first_hex(focal_vs_muted, ["muted_secondary"], t.chart_muted_2)
    t.chart_sequential = _first_hex_list(pal, ["sequential"], t.chart_sequential)
    t.chart_categorical = _first_hex_list(pal, ["categorical"], t.chart_categorical)

    bridge = pal.get("positive_negative_bridge", {}) if isinstance(pal, dict) else {}
    t.wf_total = _first_hex(bridge, ["start_total", "total", "anchor"], t.wf_total)
    t.wf_subtotal = _first_hex(bridge, ["subtotal"], t.wf_subtotal)
    t.wf_positive = _first_hex(bridge, ["positive", "gain", "increase"], t.wf_positive)
    t.wf_negative = _first_hex(bridge, ["negative", "loss", "decrease"], t.wf_negative)
    t.wf_connector = _first_hex(bridge, ["connector"], t.wf_connector)

    t.table_header_dark = _first_hex(tfill, ["header_dark_bg", "header_dark", "dark_header"], t.table_header_dark)
    t.table_row_alt = _first_hex(tfill, ["row_odd_bg", "row_alt", "zebra", "alt_row"], t.table_row_alt)
    t.table_highlight = _first_hex(tfill, ["highlight_bg", "highlight_col", "highlight_row", "focal_cell"], t.table_highlight)

    # Keep contrast safety even if an extracted PDF corpus has unusual hex outliers
    if relative_luminance(t.bg_light) < 0.85:
        t.bg_light = "#FFFFFF"
    if relative_luminance(t.bg_dark) > 0.20:
        t.bg_dark = "#051C2C"
    if relative_luminance(t.text_primary) > 0.25:
        t.text_primary = "#051C2C"

    return t


def apply_color_overrides(
    t: DesignTokens,
    *,
    palette: str | None = None,
    custom_colors: dict[str, Any] | None = None,
    primary_color: str | None = None,
    accent_color: str | None = None,
    secondary_color: str | None = None,
) -> DesignTokens:
    """Apply a named preset and/or custom hex overrides while deriving coherent tints & ramps."""
    presets = dict(COLOR_PRESETS)
    raw_presets = t.raw.get("color_presets") if isinstance(t.raw, dict) else None
    if isinstance(raw_presets, dict):
        for k, v in raw_presets.items():
            if isinstance(v, dict):
                presets[k] = v

    chosen: dict[str, Any] = {}
    if palette:
        key = palette.strip().lower().replace("-", "_")
        if key in presets:
            chosen.update(presets[key])

    if isinstance(custom_colors, dict):
        chosen.update(custom_colors)

    dark_val = primary_color or chosen.get("dark_anchor") or chosen.get("primary") or chosen.get("navy")
    focal_val = accent_color or chosen.get("focal_accent") or chosen.get("accent") or chosen.get("electric_blue")
    sec_val = secondary_color or chosen.get("secondary_accent") or chosen.get("secondary") or chosen.get("cyan")
    pos_val = chosen.get("positive")
    neg_val = chosen.get("negative")
    warn_val = chosen.get("warning")

    changed_core = any(bool(x) for x in (dark_val, focal_val, sec_val))

    if dark_val and HEX_RE.match(str(dark_val).strip()):
        d = normalize_hex(str(dark_val))
        # Ensure dark anchor remains dark enough for white inverse text
        if relative_luminance(d) > 0.22:
            d = blend_hex(d, "#0A0F18", 0.55)
        t.bg_dark = d
        t.accent_navy = d
        t.text_primary = d
        t.rule_header = d
        t.chart_navy = d
        t.wf_total = d
        t.table_header_dark = d
        t.surface_dark_alt = blend_hex(d, "#FFFFFF", 0.08)
        t.accent_royal = blend_hex(d, focal_val if focal_val and HEX_RE.match(str(focal_val).strip()) else t.accent_blue, 0.28)
        t.wf_subtotal = t.accent_royal

    if focal_val and HEX_RE.match(str(focal_val).strip()):
        f = normalize_hex(str(focal_val))
        t.accent_blue = f
        t.chart_focal = f
        t.wf_positive = f
        t.accent_mid_blue = blend_hex(t.bg_dark, f, 0.65)

    if sec_val and HEX_RE.match(str(sec_val).strip()):
        s = normalize_hex(str(sec_val))
        t.accent_cyan = s
        t.accent_teal = s

    if pos_val and HEX_RE.match(str(pos_val).strip()):
        t.positive = normalize_hex(str(pos_val))
        t.positive_bg = blend_hex(t.positive, "#FFFFFF", 0.88)

    if neg_val and HEX_RE.match(str(neg_val).strip()):
        t.negative = normalize_hex(str(neg_val))
        t.wf_negative = t.negative
        t.negative_bg = blend_hex(t.negative, "#FFFFFF", 0.88)

    if warn_val and HEX_RE.match(str(warn_val).strip()):
        t.warning = normalize_hex(str(warn_val))
        t.warning_bg = blend_hex(t.warning, "#FFFFFF", 0.88)

    if changed_core:
        tint_override = chosen.get("surface_tint")
        hl_override = chosen.get("table_highlight")
        ondark_override = chosen.get("on_dark_accent")
        t.surface_tint = (
            normalize_hex(str(tint_override))
            if tint_override and HEX_RE.match(str(tint_override).strip())
            else blend_hex(t.accent_blue, "#FFFFFF", 0.91)
        )
        t.table_highlight = (
            normalize_hex(str(hl_override))
            if hl_override and HEX_RE.match(str(hl_override).strip())
            else blend_hex(t.accent_blue, "#FFFFFF", 0.90)
        )
        t.accent_on_dark = (
            normalize_hex(str(ondark_override))
            if ondark_override and HEX_RE.match(str(ondark_override).strip())
            else blend_hex(t.accent_cyan, "#FFFFFF", 0.45)
        )
        seq_override = chosen.get("chart_sequential")
        if isinstance(seq_override, list) and len(seq_override) >= 4:
            t.chart_sequential = [normalize_hex(str(c)) for c in seq_override if HEX_RE.match(str(c).strip())]
        else:
            t.chart_sequential = [
                t.bg_dark,
                blend_hex(t.bg_dark, t.accent_blue, 0.35),
                blend_hex(t.bg_dark, t.accent_blue, 0.68),
                t.accent_blue,
                t.accent_cyan,
                blend_hex(t.accent_cyan, "#FFFFFF", 0.48),
            ]
        t.chart_categorical = [
            t.bg_dark,
            t.accent_blue,
            t.accent_cyan,
            "#64748B",
            "#94A3B8",
            t.chart_muted,
        ]
    else:
        t.accent_on_dark = blend_hex(t.accent_cyan, "#FFFFFF", 0.45)

    return t


def apply_presentation_modes(
    tokens: DesignTokens,
    *,
    density_mode: str | None = None,
    surface_mode: str | None = None,
) -> DesignTokens:
    """Apply optional density_mode ('reading_first' | 'speaker_led') and surface_mode ('crisp' | 'warm_editorial')."""
    t = tokens
    if density_mode:
        dm = density_mode.strip().lower()
        if dm in ("reading_first", "speaker_led"):
            t.density_mode = dm
            if dm == "speaker_led":
                if hasattr(t, "sizes") and isinstance(t.sizes, dict):
                    t.sizes["body_primary"] = max(float(t.sizes.get("body_primary", 11.0)), 12.5)
                    t.sizes["body_secondary"] = max(float(t.sizes.get("body_secondary", 9.5)), 10.5)
                    t.sizes["action_title"] = max(float(t.sizes.get("action_title", 21.0)), 22.0)
                    t.sizes["section_header"] = max(float(t.sizes.get("section_header", 13.0)), 14.0)
    if surface_mode:
        sm = surface_mode.strip().lower()
        if sm in ("crisp", "warm_editorial"):
            t.surface_mode = sm
            if sm == "warm_editorial":
                t.bg_light = "#FBFBFA"
                t.surface_subtle = "#F4F3EF"
                t.surface_muted = "#EAE8E1"
                t.text_body = "#1A1A19"
                t.rule_subtle = "#E5E4DF"
                t.card_border = "#E2E0D8"
                t.table_row_alt = "#F7F6F2"
    return t
