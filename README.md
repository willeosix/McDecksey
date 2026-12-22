# McDecksey

**McKinsey-inspired strategy-consulting and business-analysis slide compiler for AI coding agents.**

McDecksey turns raw notes, executive briefs, and financial data into clean, editable **16:9 widescreen decks** for both **Microsoft PowerPoint (`.pptx`)** and **Google Slides** from a single JSON specification. Instead of fighting fragile slide templates or hand-positioning boxes, your agent recommends the right business frameworks first, compiles deterministic geometry onto a 12-column snap grid, and validates every slide for overlap and canvas bounds before you ever open the file.

<p align="center">
  <img src="docs/assets/showcase/01_cs_architecture_oceanic.png" alt="Computer Science Layered Architecture" width="48%" />
  <img src="docs/assets/showcase/02_env_fishbone_earth.png" alt="Environmental Science Fishbone Diagram" width="48%" />
</p>
<p align="center">
  <img src="docs/assets/showcase/06_app_pitch_serenity.png" alt="App Pitch Product Showcase" width="48%" />
  <img src="docs/assets/showcase/08_id_swot_mint.png" alt="Bahasa Indonesia SWOT and TOWS" width="48%" />
</p>
<p align="center">
  <a href="docs/catalog.md"><strong>Browse all 14 cross-domain showcase slides in the Visual Catalog -></strong></a>
</p>

---

## Why McDecksey?

Most AI slide generators either output generic bullet lists or rasterize slides into uneditable images. McDecksey separates **narrative & data** (`deck_spec.json`) from **visual engineering** (design tokens, 12-column grid, vector charts, and dual renderers):

- **Consults and auditions before building:** Maps your raw data against a built-in Data-to-Framework matrix, optionally renders a side-by-side palette audition sheet (`--audition`), and visually researches any custom diagram outside the 28 built-in archetypes.
- **Native PowerPoint and Google Slides parity:** Every slide compiles to `960 x 540 pt` (`13.333" x 7.5"`) PowerPoint `.pptx` and scales uniformly by `0.75x` to Google Slides' native `720 x 405 pt` canvas (supporting REST `raw-batch` with `--delete-default-slide` and `gslides mutate batch` CLI JSON).
- **Automated geometry, math, OOXML, and visual QA:** `--validate` checks bounds, overlaps, waterfall bridge math, placeholder leaks, and OOXML XML integrity, while `--render-preview` exports slide PNGs and stitches a labeled `contact_sheet.png` alongside a structured `repair_packet.json`.
- **Direct CSV/Excel ingestion & existing `.pptx` support:** Charts and tables can pull live numbers from `.csv` or `.xlsx` via `data_ref`, and `inspect_deck.py` audits existing `.pptx` decks or extracts corporate theme tokens from `.pptx` templates.
- **18 curated color presets + editorial & density modes:** Includes 18 high-contrast presentation palettes (plus `mckinsey_classic`), custom brand hex overrides, `reading_first` vs. `speaker_led` density modes, and `crisp` vs. `warm_editorial` surfaces.
- **Bahasa Indonesia ready:** Switch to `--language id` (`meta.language: "id"`) for natural Indonesian executive copy and `Sumber:` citations while keeping consulting frameworks and financial terms in English (`EBITDA`, `CAGR`, `TAM/SAM/SOM`, `Porter's Five Forces`, `SWOT/TOWS`, `Waterfall`, `KPI`, `ROI`).
- **Executive navigation built in:** Supports docked `KEY TAKEAWAY` strips above the footer on dense analytical slides and a segmented bottom section progress bar so viewers always know where they are in the deck.

---

## How It Works

```mermaid
flowchart LR
    A["Raw Prompt, Research Notes,<br/>or Financial Data"] --> B["1. Framework Recommender<br/>(diagram_decision_matrix.md)"]
    B -->|"User confirms outline,<br/>diagrams & palette"| C["2. Author deck_spec.json<br/>(22 Archetypes + 9 Charts)"]
    T["Optional: PDF Corpus<br/>(extract_tokens.py)"] -.->|"Custom style_tokens.json"| D
    C --> D["3. Deterministic Compiler<br/>(build_deck.py -> DeckIR)"]
    D --> E["Microsoft PowerPoint<br/>.pptx (960 x 540 pt)"]
    D --> F["Google Slides JSON<br/>REST raw-batch & CLI (720 x 405 pt)"]
    E --> G["4. Geometry Validator<br/>(--validate: bounds & overlap)"]
    F --> G
```

Every slide passes through a single intermediate representation (`DeckIR`) anchored to a 12-column snap grid:

```mermaid
flowchart TD
    subgraph Canvas["16:9 Slide Anatomy (960 x 540 pt PowerPoint  |  720 x 405 pt Google Slides)"]
        direction TB
        H["Header Band: Eyebrow Kicker + 1-2 Line Action Title + 0.75pt Divider"]
        B["12-Column Content Zone: Charts, Diagrams, Tables, or Multi-Column Cards"]
        K["Optional KEY TAKEAWAY Strip (auto-shrinks content zone to prevent overlap)"]
        F["Footer Band: Footnote + Source / Sumber Citation + Slide Number"]
        P["Optional Bottom Section Progress Bar (Completed | Active | Upcoming)"]
        H --> B --> K --> F --> P
    end
```

---

## Slide Archetypes & Consulting Charts

McDecksey ships with **28 slide archetypes** and **9 native chart types**, covering McKinsey-inspired executive decks, clean corporate business analysis, and investor briefings:

| Category | Built-in Archetypes & Charts |
| :--- | :--- |
| **Structure & Synthesis** | `cover_dark`, `cover_light`, `section_divider`, `executive_summary` (SCR), `multi_column` (composable 12-grid), `kpi_metric_callouts`, `closing_cta` |
| **Quantitative Charts (`chart_exhibit`)** | `waterfall`, `marimekko`, `scatter_quadrant`, `clustered_column`, `stacked_column`, `100_stacked_column`, `horizontal_bar`, `line` (with forecast shading), `donut` (with center KPI) |
| **Business Analysis Frameworks** | `diagram_porters_five_forces`, `diagram_matrix_3x3` (GE-McKinsey & Risk Heatmap), `diagram_tam_sam_som`, `diagram_funnel`, `diagram_swot_tows`, `diagram_business_model_canvas`, `diagram_fishbone`, `diagram_hub_and_spoke` (McKinsey 7S / Ecosystem) |
| **Operations & Execution** | `diagram_process_chevrons`, `diagram_issue_tree`, `diagram_matrix_2x2`, `diagram_layered_stack`, `diagram_transformation_shift` (`From -> To`), `diagram_gantt_roadmap`, `comparison_table` (with native vector Harvey Balls & status pills) |
| **Executive & Pitch Briefings** | `quote_pullout`, `pricing_tiers`, `team_grid`, `logo_traction_wall`, `product_showcase` (with native `ImageIR` + `meta.logo` support) |

<p align="center">
  <img src="docs/assets/slide_gantt_roadmap.png" alt="Execution Gantt Roadmap Slide" width="76%" />
</p>

---

## Color Presets & Brand Adaptation

Pass `--palette <name>` (or set `meta.palette` in `deck_spec.json`), or override any deck with your own brand hex codes (`--primary-color`, `--accent-color`, `--secondary-color`). The compiler automatically derives soft card tints, table highlights, high-contrast on-dark accents, and 6-step sequential chart ramps.

<details>
<summary><strong>View all 19 built-in color presets</strong></summary>

| Preset Key | Dark Anchor | Focal Accent | Secondary | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| `mckinsey_classic` | `#051C2C` | `#2251FF` | `#00A9F4` | Corporate strategy, M&A, general consulting |
| `ocean_blue_serenity` | `#03045E` | `#0077B6` | `#00B4D8` | Enterprise SaaS, banking, consulting scale |
| `blue_white_pop_red` | `#002B5B` | `#E63946` | `#3FA9F5` | Financial reports, government, authoritative pitches |
| `bold_vibrant` | `#0A2540` | `#007BFF` | `#FF6F00` | Startup pitches, sales, high-energy decks |
| `minimalist_monochrome` | `#222222` | `#555555` | `#888888` | Board memos, audit, legal, data-heavy reports |
| `soft_pastels` | `#2D3A3A` | `#5E9E89` | `#C285A8` | Workshops, wellness, education |
| `earth_tones` | `#2E4600` | `#486B00` | `#7D4427` | ESG, sustainability, agriculture, energy transition |
| `black_yellow_impact` | `#000000` | `#B89500` | `#FFD60A` | Safety, urgent alerts, high-impact executive briefs |
| `ocean_blues_greens` | `#004D4D` | `#007F7F` | `#00CED1` | Healthcare, biotech, climate, science |
| `luxury_gold_navy` | `#0A1172` | `#B8860B` | `#FFD700` | Luxury retail, private wealth, executive galas |
| `modern_gradient` | `#4B0082` | `#9400D3` | `#FF007F` | Consumer apps, AI launches, youth brands |
| `neutral_bold_accent` | `#333333` | `#FF5733` | `#666666` | Operations, marketing, focused single-accent decks |
| `watermelon_sorbet` | `#073B4C` | `#118AB2` | `#EF476F` | Growth strategy, consumer tech, clean corporate |
| `autumn_harvest` | `#202C39` | `#D87236` | `#F29559` | Industrials, real estate, logistics, energy |
| `mint_chocolate` | `#414535` | `#618985` | `#C19875` | CPG, F&B, retail, hospitality |
| `oceanic_blue_symphony` | `#21295C` | `#1C77C3` | `#397F7F` | Fintech, telecom, policy, healthcare |
| `monochrome_chic_bliss` | `#251F1B` | `#EB5757` | `#F28D5A` | Media, brand strategy, executive pitches |
| `retro_lizard_groove` | `#75485E` | `#007EA7` | `#ED7D31` | Multi-category infographics, portfolio comparisons |
| `java_ocean_breeze` | `#001B2E` | `#0F8B8D` | `#E49273` | Regional strategy, maritime, climate tech |

</details>

---

## Quickstart

### 1. Install as an Agent Skill

Clone the repository or copy `.agents/skills/mcdecksey/` into your project's `.agents/skills/` directory, then install Python 3.12+ dependencies:

```bash
pip install -r requirements.txt
```

### 2. Compile a Deck (PowerPoint + Google Slides)

```bash
python .agents/skills/mcdecksey/scripts/build_deck.py \
  --spec .agents/skills/mcdecksey/examples/showcase_deck_spec.json \
  --tokens style_tokens.json \
  --out-pptx output/deck.pptx \
  --out-gslides output/gslides_rest.json \
  --out-gslides-cli output/gslides_cli.json \
  --palette ocean_blue_serenity \
  --language en \
  --validate
```

To push directly into Google Slides using the `gslides` CLI (prefer `raw-batch` for exact native shape outlines and typography):

```bash
gslides mutate create --title "Executive Strategy Deck"
gslides mutate raw-batch <PRESENTATION_ID> -f output/gslides_rest.json
```

### 3. Extract Design Tokens from Your Own PDF Library (Optional)

```bash
python .agents/skills/mcdecksey/scripts/extract_tokens.py \
  --input ./path/to/reference_pdfs \
  --output custom_tokens.json \
  --max-pages-per-deck 25 \
  --schema .agents/skills/mcdecksey/resources/style_tokens.schema.json
```

### 4. Export Companion Deliverables (Speaker Script & Pre-Read Memo)

```bash
python .agents/skills/mcdecksey/scripts/export_companions.py \
  --spec deck_spec.json \
  --preview-dir workspace/qa/preview \
  --out-script workspace/output/speaker_script.html \
  --out-memo workspace/output/preread_memo.html \
  --embed-images
```

---

## Repository Structure

McDecksey keeps the standard `.agents/skills/mcdecksey/` discovery root intact for Agent Skill compatibility while pairing it with a lightweight root `AGENTS.md` context map:

```text
McDecksey/
├── AGENTS.md                                       # Agent routing catalog (context map)
├── README.md                                       # Visual overview and quickstart
├── requirements.txt                                # Python 3.12+ dependencies
├── style_tokens.json                               # Validated 16:9 design tokens
├── slide_rules.md                                  # Visual geometry and layout rules
├── docs/assets/                                    # Rendered showcase slide previews
├── tests/                                          # Permanent pytest regression suite (29 tests)
└── .agents/skills/mcdecksey/
    ├── SKILL.md                                    # Skill manifest and execution workflows
    ├── examples/showcase_deck_spec.json            # 30-slide reference covering all 22 archetypes
    ├── references/
    │   ├── diagram_decision_matrix.md              # Pre-build framework recommender & custom lookup
    │   └── deck_spec_reference.md                  # Full deck_spec.json schema reference
    ├── resources/
    │   ├── style_tokens.json                       # Synced copy of design tokens
    │   ├── style_tokens.schema.json                # Draft 2020-12 JSON Schema contract
    │   └── slide_rules.md                          # Synced copy of slide rules
    └── scripts/
        ├── build_deck.py                           # Dual-target PPTX + Google Slides compiler CLI
        ├── extract_tokens.py                       # PDF corpus token extractor CLI
        └── mcdecksey/                              # IR, archetypes, charts, diagrams, renderers, validator
```

---

## Running Tests

```bash
python -m ruff check .agents/skills/mcdecksey/scripts tests
python -m pytest -v tests/
```
