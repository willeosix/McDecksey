<p align="center">
  <img src="docs/assets/banner_hero.png" alt="McDecksey — 16:9 Strategy and Research Slide Compiler for AI Agents" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Targets-PowerPoint%20%2B%20Google%20Slides-051C2C?style=flat-square" alt="PowerPoint and Google Slides" />
  <img src="https://img.shields.io/badge/Archetypes-28%20Layouts%20%C2%B7%209%20Charts-2251FF?style=flat-square" alt="28 Layouts and 9 Charts" />
  <img src="https://img.shields.io/badge/Palettes-19%20Curated%20%2B%20Custom%20Hex-0F8B8D?style=flat-square" alt="19 Curated Palettes" />
  <img src="https://img.shields.io/badge/Languages-English%20%C2%B7%20Bahasa%20Indonesia-486B00?style=flat-square" alt="English and Bahasa Indonesia" />
  <img src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=flat-square" alt="Python 3.12+" />
  <img src="https://img.shields.io/badge/Tests-35%20Passing-0F766E?style=flat-square" alt="35 Tests Passing" />
</p>

<h3 align="center">
  Turn full research papers, lab data, app briefs, and notes into editable 16:9 PowerPoint and Google Slides decks—with consulting-grade layout discipline and zero AI-template clutter.
</h3>

---

## Real Output Across Domains, Layouts, and Palettes

Every slide below was compiled deterministically from a JSON spec (`deck_spec.json`) with **zero manual post-editing**—spanning Computer Science, Environmental Science, Public Policy, App Pitches, Development Economics, and Bahasa Indonesia group assignments:

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/showcase/01_cs_architecture_oceanic.png" alt="Computer Science Layered Architecture" />
      <br /><sub><strong>Computer Science</strong> · <code>diagram_layered_stack</code> · <code>oceanic_blue_symphony</code></sub>
    </td>
    <td width="50%">
      <img src="docs/assets/showcase/02_env_fishbone_earth.png" alt="Environmental Science Fishbone Diagram" />
      <br /><sub><strong>Environmental Science</strong> · <code>diagram_fishbone</code> · <code>earth_tones</code> · <code>warm_editorial</code></sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/assets/showcase/03_policy_risk3x3_popred.png" alt="Public Policy 3x3 Risk Heatmap" />
      <br /><sub><strong>Public Policy</strong> · <code>diagram_matrix_3x3</code> · <code>blue_white_pop_red</code></sub>
    </td>
    <td width="50%">
      <img src="docs/assets/showcase/06_app_pitch_serenity.png" alt="App Pitch Product Showcase" />
      <br /><sub><strong>Application Pitch</strong> · <code>product_showcase</code> · <code>ocean_blue_serenity</code> · <code>speaker_led</code></sub>
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="docs/assets/showcase/07_econ_scatter_java.png" alt="ASEAN Economics Scatter Quadrant" />
      <br /><sub><strong>Development Economics</strong> · <code>scatter_quadrant</code> · <code>java_ocean_breeze</code></sub>
    </td>
    <td width="50%">
      <img src="docs/assets/showcase/08_id_swot_mint.png" alt="Bahasa Indonesia SWOT and TOWS" />
      <br /><sub><strong>Bahasa Indonesia (<code>--language id</code>)</strong> · <code>diagram_swot_tows</code> · <code>mint_chocolate</code></sub>
    </td>
  </tr>
</table>

<p align="center">
  <a href="docs/catalog.md"><strong>Browse all 14 cross-domain showcase slides in the Visual Catalog -></strong></a>
</p>

---

## Why McDecksey?

Most AI slide generators either dump bullet walls onto generic templates or export flattened images you cannot edit before a deadline. McDecksey separates **research & narrative** from **visual engineering**, giving AI coding agents a deterministic layout compiler and visual QA loop:

| Capability | What It Does for You |
| :--- | :--- |
| **Interviews Before Building** | Asks 4–5 focused questions (use case, audience density, style profile, language, palette) and recommends frameworks + alternatives from your research before writing a single slide. |
| **Dual Native Output** | Compiles one `deck_spec.json` to native editable **Microsoft PowerPoint (`.pptx`, `960 x 540 pt`)** and **Google Slides (`720 x 405 pt` REST `raw-batch` & CLI JSON)** with exact `0.75x` scaling. |
| **Unslopped Editorial Craft** | Uses open whitespace, quiet `0.5pt` hairlines, and one bright focal exhibit per slide—no neon glows, stacked card clutter, decorative pill spam, or emojis. |
| **Built-In Visual & Math QA** | `--validate` checks bounds, overlaps, waterfall math reconciliation, placeholder leaks, and OOXML integrity; `--render-preview` stitches a labeled `contact_sheet.png` + `repair_packet.json`. |
| **Live Palette Auditioning** | Run `--audition` to render 2 representative slides across 3 candidate palettes side by side (`audition_sheet.png`) before compiling the full deck. |
| **CSV/Excel & Existing `.pptx`** | Pulls live chart/table numbers via `data_ref`, audits existing `.pptx` decks (`inspect_deck.py audit`), and extracts themes from corporate `.pptx` or PDF libraries. |
| **Companion Deliverables** | Exports a print-ready **Speaker Script** (1 slide + podium notes per page) and a single-column **Executive / Research Pre-Read Memo** from the same deck spec. |
| **Extensible Style Profiles** | Ships with McKinsey-inspired visual defaults (`resources/profiles/mckinsey.json`) and a plug-in `--style-profile` slot ready for future reference packs (such as BCG). |

---

## Built for Students, Researchers, and Analysts Across Every Major

| Use Case / Domain | Typical Input | Recommended Frameworks & Layouts |
| :--- | :--- | :--- |
| **App & Startup Pitch Decks** | Product brief, UI screenshots, pricing, traction | `cover_dark`, `product_showcase`, `diagram_tam_sam_som`, `pricing_tiers`, `logo_traction_wall`, `team_grid`, `closing_cta` |
| **STEM, CS & Engineering** | Lab papers, architecture docs, benchmark CSVs | `diagram_layered_stack`, `diagram_process_chevrons`, `chart_exhibit` (`line` / `scatter_quadrant`), `comparison_table`, `kpi_metric_callouts` |
| **Policy, Law & Social Sciences** | Literature review, interviews, survey tables | `diagram_fishbone`, `diagram_matrix_3x3`, `diagram_hub_and_spoke`, `quote_pullout`, `chart_exhibit` (`100_stacked_column`) |
| **Group Assignments & Defenses** | Full Word/PDF reports, mixed quantitative data | `executive_summary`, `diagram_issue_tree`, `chart_exhibit`, `comparison_table`, `closing_cta` + Speaker Script |
| **Organization & Strategy Analysis** | Club/company audits, P&Ls, restructuring plans | `diagram_swot_tows`, `diagram_porters_five_forces`, `diagram_business_model_canvas`, `waterfall`, `marimekko`, `diagram_gantt_roadmap` |

Need a diagram outside the 28 built-in archetypes (for example, Ansoff Matrix, Value Chain, or Kano Model)? The skill's **On-Demand Custom Diagram Protocol** searches visual references, inspects the layout, and builds it natively in your active theme.

---

## How the Pipeline Works

```mermaid
flowchart LR
    A["Full Research Paper,<br/>CSV/Excel, or Prompt"] --> B["1. Pre-Build Interview<br/>& Framework Recommender"]
    B -->|"User confirms outline,<br/>layouts & palette"| C["2. Author deck_spec.json<br/>(28 Archetypes + 9 Charts)"]
    T["Optional: PDF / PPTX<br/>Theme Extractor"] -.->|"style_tokens.json<br/>or --style-profile"| D
    C --> D["3. Deterministic Compiler<br/>(build_deck.py -> DeckIR)"]
    D --> E[".pptx (960 x 540 pt)<br/>+ Contact Sheet PNG"]
    D --> F["Google Slides JSON<br/>(720 x 405 pt raw-batch)"]
    D --> H["Companion HTML<br/>Speaker Script & Pre-Read"]
    E --> G["4. Validator<br/>(Bounds, Math, OOXML, Variety)"]
    F --> G
```

Every content slide snaps to a clean 12-column grid with automatic non-overlapping chrome:

```mermaid
flowchart TD
    subgraph Canvas["16:9 Slide Anatomy (960 x 540 pt PowerPoint  |  720 x 405 pt Google Slides)"]
        direction TB
        H["Header Band: Eyebrow Kicker + 1-2 Line Action Title + 0.75pt Divider"]
        B["12-Column Content Zone: Exhibits, Diagrams, Tables, Images, or Hairline Columns"]
        K["Optional KEY TAKEAWAY Strip (auto-shrinks content zone to prevent overlap)"]
        F["Footer Band: Footnote + Source / Sumber Citation + Slide Number"]
        P["Optional Bottom Section Progress Bar (Completed | Active | Upcoming)"]
        H --> B --> K --> F --> P
    end
```

---

## 28 Built-In Archetypes & 9 Consulting Charts

| Category | Built-In Layouts & Charts |
| :--- | :--- |
| **Structure & Synthesis** | `cover_dark`, `cover_light`, `section_divider`, `executive_summary` (SCR), `multi_column`, `kpi_metric_callouts`, `closing_cta` |
| **Quantitative Charts (`chart_exhibit`)** | `waterfall`, `marimekko`, `scatter_quadrant`, `clustered_column`, `stacked_column`, `100_stacked_column`, `horizontal_bar`, `line`, `donut` |
| **Business & Research Frameworks** | `diagram_porters_five_forces`, `diagram_matrix_3x3` (GE-McKinsey & Risk Heatmap), `diagram_tam_sam_som`, `diagram_funnel`, `diagram_swot_tows`, `diagram_business_model_canvas`, `diagram_fishbone`, `diagram_hub_and_spoke` (McKinsey 7S / Ecosystem) |
| **Systems, Ops & Comparisons** | `diagram_process_chevrons`, `diagram_issue_tree`, `diagram_matrix_2x2`, `diagram_layered_stack`, `diagram_transformation_shift`, `diagram_gantt_roadmap`, `comparison_table` (with native vector Harvey Balls & status pills) |
| **Pitch & Editorial Briefings** | `quote_pullout`, `pricing_tiers`, `team_grid`, `logo_traction_wall`, `product_showcase` (with `ImageIR` + `meta.logo` support) |

<p align="center">
  <img src="docs/assets/slide_waterfall_bridge.png" alt="Waterfall Bridge Exhibit" width="48%" />
  <img src="docs/assets/slide_gantt_roadmap.png" alt="Execution Gantt Roadmap" width="48%" />
</p>

---

## 19 Curated Color Presets & Brand Adaptation

Pick any preset via `--palette <name>`, blend your own brand with `--primary-color`, `--accent-color`, and `--secondary-color`, or toggle `--surface warm_editorial` and `--density speaker_led`.

<details>
<summary><strong>View all 19 curated color presets (My Presentation Designer + Coolors Popular PowerPoint)</strong></summary>

| Preset Key | Dark Anchor | Focal Accent | Secondary | Best Fit |
| :--- | :--- | :--- | :--- | :--- |
| `mckinsey_classic` | `#051C2C` | `#2251FF` | `#00A9F4` | Corporate strategy, M&A, general consulting |
| `ocean_blue_serenity` | `#03045E` | `#0077B6` | `#00B4D8` | Enterprise SaaS, banking, app pitches |
| `blue_white_pop_red` | `#002B5B` | `#E63946` | `#3FA9F5` | Public policy, finance, authoritative briefs |
| `bold_vibrant` | `#0A2540` | `#007BFF` | `#FF6F00` | Startup pitches, sales, high-energy talks |
| `minimalist_monochrome` | `#222222` | `#555555` | `#888888` | Board memos, legal, academic defenses |
| `soft_pastels` | `#2D3A3A` | `#5E9E89` | `#C285A8` | Workshops, wellness, education |
| `earth_tones` | `#2E4600` | `#486B00` | `#7D4427` | Environmental science, ESG, sustainability |
| `black_yellow_impact` | `#000000` | `#B89500` | `#FFD60A` | Safety, urgent alerts, high-impact briefs |
| `ocean_blues_greens` | `#004D4D` | `#007F7F` | `#00CED1` | Public health, biotech, science |
| `luxury_gold_navy` | `#0A1172` | `#B8860B` | `#FFD700` | Capstone awards, executive galas, private wealth |
| `modern_gradient` | `#4B0082` | `#9400D3` | `#FF007F` | Consumer apps, AI launches, youth brands |
| `neutral_bold_accent` | `#333333` | `#FF5733` | `#666666` | Operations, marketing, focused single-accent decks |
| `watermelon_sorbet` | `#073B4C` | `#118AB2` | `#EF476F` | Growth strategy, consumer tech |
| `autumn_harvest` | `#202C39` | `#D87236` | `#F29559` | Organization analysis, industrials, logistics |
| `mint_chocolate` | `#414535` | `#618985` | `#C19875` | F&B, retail, hospitality, CPG |
| `oceanic_blue_symphony` | `#21295C` | `#1C77C3` | `#397F7F` | Computer science, fintech, telecom |
| `monochrome_chic_bliss` | `#251F1B` | `#EB5757` | `#F28D5A` | Qualitative research, media, brand strategy |
| `retro_lizard_groove` | `#75485E` | `#007EA7` | `#ED7D31` | Multi-category infographics, portfolio comparisons |
| `java_ocean_breeze` | `#001B2E` | `#0F8B8D` | `#E49273` | Development economics, maritime, climate tech |

</details>

---

## Quickstart

### 1. Install Dependencies

Clone the repository or copy `.agents/skills/mcdecksey/` into your project's `.agents/skills/` folder, then install Python 3.12+ dependencies:

```bash
pip install -r requirements.txt
```

### 2. Compile, Validate, and Render a Visual Contact Sheet

```bash
python .agents/skills/mcdecksey/scripts/build_deck.py \
  --spec .agents/skills/mcdecksey/examples/showcase_deck_spec.json \
  --workspace ./my_deck_workspace \
  --render-preview ./my_deck_workspace/qa/preview \
  --palette ocean_blue_serenity \
  --density reading_first \
  --surface crisp \
  --language en \
  --delete-default-slide \
  --validate
```

### 3. Audition Palettes Visually Before Building

```bash
python .agents/skills/mcdecksey/scripts/build_deck.py \
  --spec deck_spec.json \
  --audition mckinsey_classic ocean_blue_serenity autumn_harvest
```

### 4. Push Directly to Google Slides (`raw-batch`)

```bash
gslides mutate create --title "Research & Strategy Deck"
gslides mutate raw-batch <PRESENTATION_ID> -f ./my_deck_workspace/output/gslides_rest.json
```

### 5. Audit an Existing `.pptx` or Extract a Corporate Theme

```bash
python .agents/skills/mcdecksey/scripts/inspect_deck.py audit --input existing.pptx --output audit.json
python .agents/skills/mcdecksey/scripts/inspect_deck.py extract-style --input template.pptx --output theme_tokens.json
```

### 6. Export Companion Deliverables (Speaker Script & Pre-Read Memo)

```bash
python .agents/skills/mcdecksey/scripts/export_companions.py \
  --spec deck_spec.json \
  --preview-dir ./my_deck_workspace/qa/preview \
  --out-script ./my_deck_workspace/output/speaker_script.html \
  --out-memo ./my_deck_workspace/output/preread_memo.html \
  --embed-images
```

---

## Repository Structure

```text
McDecksey/
├── AGENTS.md                                       # Agent routing catalog (context map)
├── README.md                                       # Visual overview and quickstart
├── requirements.txt                                # Python 3.12+ dependencies
├── style_tokens.json                               # Validated 16:9 design tokens
├── slide_rules.md                                  # Visual geometry and layout rules
├── docs/
│   ├── catalog.md                                  # 14-slide cross-domain visual showcase
│   └── assets/                                     # Hero banner & rendered slide previews
├── tests/                                          # Permanent pytest regression suite (35 tests)
└── .agents/skills/mcdecksey/
    ├── SKILL.md                                    # Skill manifest, interview gate & workflows
    ├── examples/showcase_deck_spec.json            # 30-slide reference covering core archetypes
    ├── references/
    │   ├── diagram_decision_matrix.md              # Cross-domain recommender & custom diagram protocol
    │   └── deck_spec_reference.md                  # Complete deck_spec.json schema reference
    ├── resources/
    │   ├── profiles/                               # Extensible reference profiles (mckinsey.json; ready for bcg.json)
    │   ├── style_tokens.json                       # Synced design tokens
    │   ├── style_tokens.schema.json                # Draft 2020-12 JSON Schema contract
    │   └── slide_rules.md                          # Synced slide rules
    └── scripts/
        ├── build_deck.py                           # Dual-target PPTX + Google Slides compiler CLI
        ├── extract_tokens.py                       # PDF corpus token extractor CLI
        ├── inspect_deck.py                         # Existing .pptx auditor & theme extractor CLI
        ├── export_companions.py                    # Speaker Script & Pre-Read Memo HTML exporter
        └── mcdecksey/                              # IR, archetypes, charts, diagrams, preview, validator
```

---

## Running Tests

```bash
python -m ruff check .agents/skills/mcdecksey/scripts tests
python -m pytest -v tests/
```
