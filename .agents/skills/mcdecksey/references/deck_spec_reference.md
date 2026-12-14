# Deck specification reference (`deck_spec.json`)

`scripts/build_deck.py` compiles a UTF-8 JSON deck specification into native Microsoft PowerPoint (`.pptx`), Google Slides REST `presentations.batchUpdate` JSON, and `gslides mutate batch` CLI payloads. Every field name documented below matches the compiler implementation in `scripts/mcdecksey/`.

## 1. Top-level deck envelope

A `deck_spec.json` document contains two top-level keys: `meta` and `slides`.

```json
{
  "meta": {
    "title": "Industrial Grid Modernization 2026-2032",
    "subtitle": "Capturing $185B in Electrification, Storage, and Grid-Edge Value",
    "client": "NorthStar Energy Systems",
    "author": "Strategy & Operations Practice",
    "date": "April 2026",
    "confidentiality": "CONFIDENTIAL",
    "theme": "modern_16x9",
    "font_mode": "universal",
    "default_source": "Source: Company filings; IEA; Team analysis"
  },
  "slides": []
}
```

| Field | Type | Required | Default | Description |
| :--- | :--- | :--- | :--- | :--- |
| `meta.title` | `string` | Yes | `"Executive Presentation"` | Deck title used for document metadata and cover fallback |
| `meta.subtitle` | `string` | No | `""` | Deck subtitle fallback on cover slides |
| `meta.client` | `string` | No | `""` | Client organization displayed in cover metadata |
| `meta.author` | `string` | No | `""` | Practice or author team name |
| `meta.date` | `string` | No | `""` | Presentation date string |
| `meta.confidentiality` | `string` | No | `""` | Confidentiality tag on cover footer |
| `meta.palette` | `string` | No | `"mckinsey_classic"` | Named preset (18 curated presets from My Presentation Designer & Coolors Popular PowerPoint: `bold_vibrant`, `minimalist_monochrome`, `blue_white_pop_red`, `soft_pastels`, `earth_tones`, `black_yellow_impact`, `ocean_blues_greens`, `luxury_gold_navy`, `modern_gradient`, `neutral_bold_accent`, `ocean_blue_serenity`, `watermelon_sorbet`, `autumn_harvest`, `mint_chocolate`, `oceanic_blue_symphony`, `monochrome_chic_bliss`, `retro_lizard_groove`, `java_ocean_breeze`, plus `mckinsey_classic`) |
| `meta.colors` | `object` | No | `{}` | Custom brand hex overrides: `{dark_anchor, focal_accent, secondary_accent, positive, negative, warning}` |
| `meta.language` | `string` | No | `"en"` | `"en"` (English) or `"id"` (Bahasa Indonesia chrome with `Sumber:` prefix while keeping English framework/consulting terms) |
| `meta.sections` | `array` | No | `[]` | Ordered list of section names rendered as a bottom progress bar on content slides (auto-inferred from `section_divider` slides when omitted) |
| `meta.font_mode` | `string` | No | `"universal"` | `"universal"` (`Georgia` + `Arial`) or `"brand"` (`Bower` + `McKinsey Sans`) |
| `meta.default_source` | `string` | No | `""` | Optional fallback `Source:` citation when a slide omits `source` |
| `slides` | `array` | Yes | `[]` | Ordered array of slide objects |

## 2. Slide envelope and color values

Every object inside `slides` shares a common outer envelope. Archetype-specific payload fields belong inside `content` (the compiler also accepts them at the top level of the slide object).

| Field | Type | Required | Description |
| :--- | :--- | :--- | :--- |
| `id` | `string` | Recommended | Unique slide identifier (for example, `"s05_ebitda_bridge"`) |
| `archetype` | `string` | Yes | One of the 22 supported archetype names listed in Section 3 |
| `kicker` | `string` | No | Uppercase eyebrow breadcrumb above the action title |
| `action_title` | `string` | Yes (content slides) | Complete 1 to 2 line answer-first headline (`title` accepted as alias) |
| `subtitle` | `string` | No | Lead scope line rendered directly below the `0.75 pt` header divider |
| `source` | `string` | Recommended | Bottom-left citation (`"Source: "` prefix added automatically if omitted) |
| `footnote` | `string` | No | Method note prepended before `source` (`"<footnote>  |  Source: ..."`) |
| `slide_number` | `int` or `string` | No | Custom slide number override (defaults to 1-based slide index) |
| `hide_slide_number` | `boolean` | No | Suppresses the bottom-right slide numeral when `true` |
| `section` | `string` or `int` | No | Active section name or 0-based index highlighted in the bottom progress bar |
| `hide_progress_bar` | `boolean` | No | Suppresses the bottom section progress bar on this slide when `true` |
| `key_takeaway` | `string`, `array`, or `object` | No | Docked left-accented `KEY TAKEAWAY` / `KEY TAKEAWAYS` synthesis strip above the footer (`key_takeaways` accepted as alias) |
| `notes` | `string` | No | Speaker notes written to PowerPoint notes slides and Google Slides notes |
| `content` | `object` | Yes | Archetype-specific data object |

### Semantic color strings

Any `color` or `accent_color` field accepts either a 6-digit hex string (`"#2251FF"`) or a semantic token alias: `accent`, `blue`, `electric_blue`, `focal`, `navy`, `deep_navy`, `royal`, `royal_blue`, `mid_blue`, `cyan`, `teal`, `positive`, `green`, `negative`, `red`, `warning`, `amber`, `muted`, `gray`, `slate`, `dark`, `light`, `white`, `subtle`, or `tint`.

## 3. Slide archetypes (14 supported types)

### 3.1 `cover_dark` and 3.2 `cover_light`

`cover_dark` renders a `#051C2C` deep-navy canvas with a `#2251FF` left accent bar and `#FFFFFF` serif typography. `cover_light` renders a `#FFFFFF` canvas with a dual `#051C2C` + `#2251FF` left bar and `#051C2C` serif typography. Both omit the standard header divider and slide number.

```json
{
  "id": "s01_cover",
  "archetype": "cover_dark",
  "content": {
    "kicker": "Board Strategy Briefing  |  NorthStar Energy",
    "title": "Capturing $185B in Grid Modernization Value",
    "subtitle": "Portfolio reallocation and 18-month execution roadmap",
    "metadata": {
      "client": "NorthStar Energy",
      "author": "Strategy Practice",
      "date": "April 2026",
      "confidentiality": "CONFIDENTIAL"
    }
  }
}
```

### 3.3 `section_divider`

Navy and white split chapter break with an oversized section numeral on the left and the deck agenda on the right.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `section_number` | `string` | Two-digit chapter numeral such as `"01"` (`number` accepted as alias) |
| `section_title` | `string` | Chapter title (`title` or `action_title` accepted as alias) |
| `section_subtitle` | `string` | Optional scope sentence (`subtitle` accepted as alias) |
| `agenda` | `array` | Optional list of `{"number": "01", "title": "...", "active": true}` items |
| `active_index` | `integer` | Optional 0-based active agenda row index when `agenda[*].active` is omitted |

### 3.4 `executive_summary`

Slide 2 synthesis combining a top `governing_thought` banner with 3 to 4 numbered argument rows.

```json
{
  "id": "s02_exec_summary",
  "archetype": "executive_summary",
  "kicker": "Executive Summary",
  "action_title": "Refocusing on grid-edge software lifts EBITDA by $225M (+54%) by 2029",
  "source": "Source: Financial model; Team analysis",
  "content": {
    "governing_label": "Governing Thought",
    "governing_thought": "Shifting capital toward grid-edge software and modular storage delivers +310 bps margin expansion in 36 months.",
    "pillars": [
      {
        "number": "01",
        "title": "Shift Capital to High-Growth Pools",
        "metric": "$185B",
        "metric_label": "2030 TAM",
        "bullets": [
          "Grid automation and BESS controls grow at 14.2% CAGR vs 3.4% for legacy hardware."
        ]
      }
    ]
  }
}
```

### 3.5 `multi_column`

Composable 2, 3, 4, or 5 column layout snapped to the 12-column grid. Each column can hold a header, top accent bar, KPI block, bullets, bottom callout, or an embedded `chart` or `table`.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `layout` | `string` | `"equal"`, `"6+6"`, `"4+4+4"`, `"3+3+3+3"`, `"4+8"`, `"8+4"`, or any `+`-joined spans summing to `12` |
| `columns` | `array` | List of column objects (2 to 5 items) |
| `columns[*].span` | `integer` | Explicit column width in 12-grid units (`1..12`), overriding `layout` if set |
| `columns[*].header` | `string` | Column title (`title` accepted as alias) |
| `columns[*].subtitle` | `string` | Secondary caption under column header |
| `columns[*].accent_color` | `string` | Hex or semantic color for the `3 pt` top accent bar |
| `columns[*].style` | `string` | `"card"` (`#F4F6F9` bordered), `"highlight"` (`#EEF4FF` blue-bordered), or `"clean"` |
| `columns[*].kpi` | `object` | Optional `{"value": "65%", "label": "Target attach rate"}` |
| `columns[*].bullets` | `array` | Strings or `{"bold_prefix": "Bundled SKUs:", "text": "Embed 3-year telemetry."}` objects |
| `columns[*].callout` | `object` | Optional lower card `{"title": "FY29 Impact", "body": "+$112M EBITDA"}` |
| `columns[*].chart` | `object` | Optional nested chart specification (any of the 9 chart types in Section 4) |
| `columns[*].table` | `object` | Optional nested table specification (same schema as `comparison_table`) |
| `bottom_banner` | `object` | Optional spanning bar `{"label": "Execution", "text": "Weekly PMO cadence."}` |

### 3.6 `kpi_metric_callouts`

Grid or horizontal strip of hero numerals (`36 to 44 pt`) with unit suffixes, delta pills, and an optional lower takeaway or chart zone.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `columns` | `integer` | Number of columns per row (defaults to `len(metrics)` up to `4`) |
| `metrics` | `array` | List of KPI objects: `value`, `unit`, `label`, `delta`, `delta_positive` (`bool`), `description`, `highlight` (`bool`) |
| `lower_takeaway` | `object` | Optional `{"title": "Board Decision", "bullets": ["..."]}` (or plain string) |
| `lower_chart` | `object` | Optional chart spec rendered in the lower band instead of `lower_takeaway` |

### 3.7 `chart_exhibit`

Primary quantitative exhibit pairing an `Exhibit N` header block with any of the 9 consulting charts and an optional right-hand (4-column) or bottom insight panel.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `exhibit_number` | `string` | Label such as `"Exhibit 1"` |
| `chart_title` | `string` | Bold analytical title of the chart |
| `unit_subtitle` | `string` | Muted unit and scope line (`"USD millions, constant 2025 dollars"`) |
| `insight_position` | `string` | `"right"` (`8+4` split), `"bottom"` (full-width chart + bottom strip), or `"none"` |
| `chart` | `object` | Chart specification object (see Section 4) |
| `insights` | `object` | `{"title": "...", "callout_metric": {"value": "4.2x", "label": "..."}, "bullets": ["..."]}` |

### 3.8 `diagram_process_chevrons`

Sequential 3 to 6 stage chevron flow with aligned activity cards and spanning bottom enabler bars.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `stages` | `array` | 3 to 6 stage objects: `number`, `title`, `duration`, `color` (optional), `items` (`string[]`), `deliverable` |
| `enablers` | `array` | Optional 1 to 2 spanning bars: `{"title": "...", "description": "...", "color": "..."}` |

### 3.9 `diagram_issue_tree`

Left-to-right MECE issue or value-driver pyramid (2 to 4 levels deep) with orthogonal elbow connectors and leaf metric badges.

```json
{
  "id": "s16_tree",
  "archetype": "diagram_issue_tree",
  "action_title": "MECE driver tree decomposes the $225M target into accountable levers",
  "source": "Source: Value Creation Office",
  "content": {
    "level_headers": ["Core Mandate", "Value Levers", "Initiatives & Impact"],
    "root": {
      "label": "Deliver +$225M EBITDA",
      "sublabel": "FY25 $420M -> FY29E $645M",
      "children": [
        {
          "label": "Commercial Growth",
          "sublabel": "+$180M",
          "highlight": true,
          "children": [
            {"label": "DERMS SaaS attach", "metric": "+$74M", "highlight": true},
            {"label": "SLA value pricing", "metric": "+$42M"}
          ]
        }
      ]
    }
  }
}
```

### 3.10 `diagram_matrix_2x2`

Arrowed X/Y strategic matrix with four quadrant containers and optional coordinate-positioned item pills.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `x_axis` | `object` | `{"label": "Execution Readiness", "low": "Complex", "high": "Ready"}` |
| `y_axis` | `object` | `{"label": "EBITDA Potential", "low": "<$15M", "high": ">$30M"}` |
| `quadrants` | `object` | Keys `top_left`, `top_right`, `bottom_left`, `bottom_right`, each `{title, subtitle, items, highlight}` |
| `plotted_items` | `array` | Optional `[{"label": "DERMS Bundle", "x": 82, "y": 86, "highlight": true, "color": "#2251FF"}]` (`x, y` in `0..100`) |

### 3.11 `diagram_layered_stack`

Horizontal architecture or operating-model stack with nested capability modules and optional vertical governance rails.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `layers` | `array` | Top-to-bottom bands: `{"name": "...", "subtitle": "...", "color": "...", "highlight": false, "modules": [{"title": "...", "detail": "...", "highlight": false}]}` |
| `left_rail` | `object` | Optional vertical rail `{"title": "Security", "items": ["..."]}` |
| `right_rail` | `object` | Optional vertical rail `{"title": "Partner APIs", "items": ["..."]}` |

### 3.12 `diagram_transformation_shift`

Structured `"From -> To"` comparison rows pairing muted legacy-state cards, directional chevrons, and accented target-state cards.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `dimension_header` | `string` | Left column header (default `"Dimension"`) |
| `from_header` | `string` | Current-state column header |
| `to_header` | `string` | Target-state column header |
| `rows` | `array` | List of `{dimension, from_title, from_detail, to_title, to_detail, impact}` objects |

### 3.13 `diagram_gantt_roadmap`

Multi-period implementation roadmap with horizontal phase bars, milestone diamonds, optional `"Today"` marker, and owner/status pills.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `periods` | `array` | Column labels (`["Q2 26", "Q3 26", "Q4 26", "Q1 27"]`) |
| `today_at` | `number` | Optional fractional period index (`0.0..len(periods)`) for dashed red vertical marker |
| `show_owner_column` | `boolean` | Appends right-hand owner/status column when `true` |
| `owner_header` | `string` | Header label for owner column (default `"Owner / Status"`) |
| `workstreams` | `array` | Rows: `{name, owner, status, bars: [{label, start, end, color, highlight}], milestones: [{at, label}]}` |
| `legend` | `array` | Optional `[{"label": "Priority Phase", "color": "#2251FF"}]` items |

### 3.14 `comparison_table`

Consulting comparison table with zero vertical borders, right-aligned numeric columns, highlighted focal columns or rows, status pills, and geometric vector Harvey Balls.

| `content` field | Type | Description |
| :--- | :--- | :--- |
| `header_style` | `string` | `"dark"` (`#051C2C` fill, white text) or `"minimal"` (white fill, `1.5 pt` bottom rule) |
| `headers` | `array` | Column header strings |
| `column_widths` | `array` | Optional relative column weights (`[2.4, 1.1, 1.2, 1.1]`) |
| `column_alignments` | `array` | Optional per-column `"left"`, `"center"`, or `"right"` overrides |
| `highlight_cols` | `array` | 0-based column indices shaded `#EEF4FF` (with `#2251FF` dark-mode header) |
| `highlight_rows` | `array` | 0-based body row indices shaded `#EEF4FF` with bold text |
| `rows` | `array` | 2D array of cell specs (see cell encodings below) |
| `harvey_legend` | `boolean` | Set `false` to hide the automatic bottom Harvey Ball legend strip |
| `takeaway` | `string` | Optional bottom synthesis bar rendered below the table |

Supported table cell encodings inside `rows[r][c]`:
- Plain string or number: `"19.5%"`, `"$420M"`, `"Substation Hardware"`
- Bold text object: `{"text": "Total Portfolio", "bold": true}`
- Native vector Harvey Ball (`0`, `25`, `50`, `75`, `100`): `"harvey:75"`, `"◕"`, or `{"harvey": 75}` (Unicode map: `○`=`0`, `◔`=`25`, `◑`=`50`, `◕`=`75`, `●`=`100`)
- Semantic status pill: `{"pill": "Defend", "tone": "positive"}` or `"pill:Critical|negative"` (`tone` values: `positive`, `negative`, `warning`, `neutral`, `accent`)

### 3.15 `diagram_porters_five_forces`

Cruciform 5-box industry structure diagram with inward arrows, `HIGH`/`MEDIUM`/`LOW` rating badges, and optional bottom `synthesis` bar.

- `new_entrants`, `suppliers`, `rivalry`, `buyers`, `substitutes`: each `{title, rating, bullets: [str]}`.
- `synthesis`: optional bottom verdict banner string.

### 3.16 `diagram_matrix_3x3`

9-box grid supporting GE-McKinsey Portfolio (`mode: "ge_mckinsey"`) or Case-Competition Risk Heatmap (`mode: "risk_heatmap"`) with optional right-hand `sidebar`.

- `mode`: `"risk_heatmap"` | `"ge_mckinsey"`.
- `x_axis`, `y_axis`: `{"label": str, "ticks": ["Low", "Medium", "High"]}`.
- `items`: `[{"label": "R1: Cell Bottleneck", "x": 2, "y": 2, "highlight": true}]` (`0..2` indices).
- `sidebar`: optional `{"title": "Priority Mitigations", "items": [{"code": "R1", "action": "..."}]}`.

### 3.17 `diagram_tam_sam_som`

Bottom-tangent concentric circles linked to bottom-up valuation cards.

- `tiers`: 3-item array `[{"code": "TAM", "title": "...", "value": "$84B", "share": "100%", "formula": "..."}]`.

### 3.18 `diagram_funnel`

Tapering conversion or screening funnel with conversion badges and driver cards.

- `stages`: `[{"label": "...", "metric": "412 deals", "conversion": "45%", "tone": "drop", "driver": "..."}]`.

### 3.19 `diagram_swot_tows`

2x2 SWOT grid with `HELPFUL`/`HARMFUL` & `INT`/`EXT` banners plus optional `tows` action cards.

- `strengths`, `weaknesses`, `opportunities`, `threats`: list of strings (or `{title, items}`).
- `tows`: optional `[{"code": "SO (Growth)", "action": "..."}]` (up to 4 cards).

### 3.20 `diagram_business_model_canvas`

Canonical 9-block Osterwalder Business Model Canvas.

- `blocks`: dict with `key_partners`, `key_activities`, `key_resources`, `value_propositions`, `customer_relationships`, `channels`, `customer_segments`, `cost_structure`, `revenue_streams` (each a list of strings).

### 3.21 `diagram_fishbone`

Ishikawa root-cause diagram with central spine arrow into `effect` head box and 4–6 category cards.

- `effect`: problem statement string.
- `categories`: `[{"name": "Supply Chain", "causes": ["...", "..."]}]`.

### 3.22 `diagram_hub_and_spoke`

Central hub node radially connected to 4–8 satellite cards (McKinsey 7S, Stakeholder Map, Core Ecosystem).

- `center`: `{"title": "Shared Values", "detail": "..."}`.
- `nodes`: `[{"category": "Hard S", "title": "Strategy", "detail": "...", "highlight": true}]`.

## 4. Consulting chart specifications (9 supported `chart.type` values)

All chart objects accept shared number-formatting keys: `value_prefix` (`"$"`), `value_suffix` (`"M"`, `"%"`, `"B"`), `decimals` (`0`, `1`), `number_format` (Excel format string override), `show_legend` (`bool`), and `show_data_labels` (`bool`).

### 4.1 `clustered_column`

- `categories`: `string[]` X-axis labels.
- `series`: `[{"name": "Grid-Edge", "values": [83, 111, 185], "focal": true, "color": "#2251FF"}]`. Non-focal series default to muted `#C5CED8`.
- `cagr_bridge` (optional): `{"from_index": 0, "to_index": 2, "label": "+14.2% CAGR"}` draws a sloped bridge arrow and centered oval badge above the columns.

### 4.2 `stacked_column`

- `categories`: `string[]` X-axis labels.
- `series`: `[{"name": "Core", "values": [...]}, {"name": "Software", "values": [...]}]`.
- `show_totals`: `boolean` (default `true`) renders bold column sums above each stacked bar.
- `cagr_bridge` (optional): `{"from_index": 0, "to_index": 4, "label": "+14.1% CAGR"}`.

### 4.3 `100_stacked_column`

- `categories`: `string[]` X-axis labels.
- `series`: stack segments normalized to `100%` per category.
- `column_totals` (optional): `string[]` total labels centered above each `100%` bar (`["$83B", "$111B", "$185B"]`).

### 4.4 `horizontal_bar`

- `categories`: `string[]` top-to-bottom ranked category labels.
- `series`: `[{"name": "2030E Pool", "values": [14.8, 12.4, 9.6], "focal": true}]`.
- `highlight_indices` (optional): `int[]` 0-based category indices highlighted in `#2251FF` while remaining bars use muted slate/gray.
- `annotations` (optional): `{"header": "5-Yr CAGR", "values": ["+16.5%", "+21.8%", "+19.4%"]}` aligned in a right-hand column.

### 4.5 `line`

- `categories`: `string[]` X-axis periods.
- `series`: `[{"name": "Plan", "values": [...], "focal": true}, {"name": "Peer Median", "values": [...], "dashed": true}]`.
- `forecast_start_index` (optional): `integer` 0-based category index where shaded forecast background and `FORECAST` marker begin.

### 4.6 `donut`

- `segments`: `[{"label": "DERMS Cloud", "value": 46, "focal": true, "color": "#2251FF"}]`.
- `center_kpi` (optional): `{"value": "$115M", "label": "Total Envelope"}` rendered inside the donut ring.

### 4.7 `waterfall`

Coordinate-computed vector bridge rendered identically in `.pptx` and Google Slides.

- `steps`: ordered list of `{"label": "FY25 Actual", "value": 420, "type": "total|subtotal|delta"}`. Use `type: "total"` for opening and closing pillars, `"subtotal"` for intermediate full-height pillars, and `"delta"` for signed floating steps (`+68`, `-72`).
- `delta_bracket` (optional): `{"from_index": 0, "to_index": 7, "label": "+$225M (+54%)"}` top-spanning orthogonal bracket with oval pill.

### 4.8 `marimekko`

Variable-width 100%-stacked market map rendered via exact vector geometry in `.pptx` and Google Slides.

- `segment_colors` (optional): `{"Substation Automation": "#051C2C", "BESS Controls": "#2251FF"}` mapping segment names to hex colors across columns.
- `columns`: `[{"label": "North America", "width_value": 81, "total_label": "$81B", "segments": [{"name": "BESS Controls", "value": 31, "focal": true}]}]`.

### 4.9 `scatter_quadrant`

Strategic X/Y bubble quadrant exhibit with median reference lines and collision-avoiding point labels.

- `x_label`, `y_label`: axis title strings.
- `x_range`, `y_range`: `[min, max]` numeric pairs (`[0, 26]`).
- `x_median`, `y_median`: numeric crosshair coordinates splitting the four quadrants.
- `quadrant_labels`: `{"top_left": "...", "top_right": "...", "bottom_left": "...", "bottom_right": "..."}`.
- `points`: `[{"label": "DERMS Cloud", "x": 22.5, "y": 31.0, "size": 370, "focal": true, "color": "#2251FF"}]`.

## 5. Compiler CLI invocation and validation

```powershell
python .agents/skills/mcdecksey/scripts/build_deck.py `
  --spec .agents/skills/mcdecksey/examples/showcase_deck_spec.json `
  --tokens style_tokens.json `
  --out-pptx deck.pptx `
  --out-gslides gslides_batch_update.json `
  --out-gslides-cli gslides_cli_batch.json `
  --palette mckinsey_classic `
  --font-mode universal `
  --validate
```

- `--out-pptx`: writes a native editable 16:9 `.pptx` (`960 x 540 pt` / `13.333" x 7.5"`).
- `--out-gslides`: writes a Google Slides REST API `presentations.batchUpdate` JSON payload (`pageSize: 720 x 405 PT`, `0.75x` scaled coordinates, native shapes, lines, and tables).
- `--out-gslides-cli`: writes a `gslides mutate batch` JSON command array scaled onto `720 x 405 pt`.
- `--palette <name>` / `--primary-color <#HEX>` / `--accent-color <#HEX>` / `--secondary-color <#HEX>`: overrides the active color scheme cleanly.
- `--validate`: checks both PowerPoint and Google Slides geometries for out-of-bounds coordinates and unintended shape overlaps, returning exit code `1` on any defect.
