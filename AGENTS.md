# McDecksey Agent Context Map

McDecksey is a standalone 16:9 strategy-consulting slide skill and dual-target compiler (Microsoft PowerPoint `.pptx` + Google Slides `720 x 405 pt` REST `raw-batch` and CLI `batch` JSON).

## Where everything lives

| Path | Role |
| :--- | :--- |
| `.agents/skills/mcdecksey/SKILL.md` | Primary skill manifest, workflows, and completion criteria |
| `.agents/skills/mcdecksey/references/diagram_decision_matrix.md` | Data-to-Framework recommendation table and on-demand custom diagram protocol |
| `.agents/skills/mcdecksey/references/deck_spec_reference.md` | Complete `deck_spec.json` schema for all 22 archetypes, 9 charts, and options |
| `.agents/skills/mcdecksey/resources/slide_rules.md` | Visual engineering rules, grid coordinates, and 18 curated color presets (mirrored at root `slide_rules.md`) |
| `.agents/skills/mcdecksey/resources/style_tokens.json` | Validated design tokens (mirrored at root `style_tokens.json`) |
| `.agents/skills/mcdecksey/resources/style_tokens.schema.json` | JSON Schema Draft 2020-12 contract for `style_tokens.json` |
| `.agents/skills/mcdecksey/scripts/build_deck.py` | Deck compiler CLI (`--spec`, `--style-profile`, `--palette`, `--language`, `--density`, `--surface`, `--workspace`, `--render-preview`, `--audition`, `--delete-default-slide`, `--validate`) |
| `.agents/skills/mcdecksey/scripts/extract_tokens.py` | PDF corpus design-token extractor CLI |
| `.agents/skills/mcdecksey/scripts/inspect_deck.py` | Existing `.pptx` deck auditor (`audit`) and corporate `.pptx` theme extractor (`extract-style`) |
| `.agents/skills/mcdecksey/scripts/export_companions.py` | Print-ready Speaker Script & Executive/Research Pre-Read Memo HTML exporter |
| `.agents/skills/mcdecksey/resources/profiles/` | Extensible reference style profiles (`mckinsey.json` default; ready for `bcg.json`) |
| `docs/catalog.md` | Visual showcase gallery across 10 cross-domain topics, layouts, and palettes |
| `tests/` | Permanent `pytest` regression suite (35 tests) |

## Routing by task

- **Build a deck:** Read `.agents/skills/mcdecksey/SKILL.md` and `references/diagram_decision_matrix.md` first; propose options to the user before compiling.
- **Change layout, colors, or renderers:** Edit modules under `.agents/skills/mcdecksey/scripts/mcdecksey/`, keep root `style_tokens.json` and `slide_rules.md` synced with `.agents/skills/mcdecksey/resources/`, and run `python -m ruff check .agents/skills/mcdecksey/scripts tests` plus `python -m pytest -v tests/`.
- **Extract tokens from a PDF library:** Run `.agents/skills/mcdecksey/scripts/extract_tokens.py`.

## Note on structure

This repository keeps `.agents/skills/mcdecksey/` intact (rather than renumbering top-level folders) so standard Agent Skill discovery (`npx skills add`) and Python imports work without extra configuration.
