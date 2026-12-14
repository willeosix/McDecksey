# McDecksey corporate slide design rules

McDecksey codifies the visual geometry, color discipline, typography, and storyline structure observed across a 94-deck (4,482-page) strategy consulting corpus. Use these rules with `style_tokens.json` and `scripts/build_deck.py` to compile executive presentations for Microsoft PowerPoint and Google Slides on any topic.

## 1. 16:9 widescreen canvas and 12-column snap grid

McDecksey standardizes on a modern 16:9 widescreen master for PowerPoint and scales deterministically onto the native Google Slides canvas.

| Target canvas | Theme key | Inches (`W x H`) | Points (`W x H`) | EMU (`W x H`) | Scale factor from `960x540` |
| :--- | :--- | :--- | :--- | :--- | :--- |
| PowerPoint Widescreen 16:9 | `modern_16x9` | `13.3333" x 7.5"` | `960.0 x 540.0 pt` | `12,192,000 x 6,858,000` | `1.00x` (canonical master) |
| Google Slides Widescreen 16:9 | `modern_16x9` | `10.0" x 5.625"` | `720.0 x 405.0 pt` | `9,144,000 x 5,143,500` | `0.75x` uniform (`x, y, w, h, pt`) |

Google Slides fixes its default 16:9 page at `720 x 405 pt`. Multiply every `960 x 540 pt` coordinate, box dimension, font size, cell padding value, and stroke width by `0.75` (`720 / 960`). That uniform `0.75x` transform preserves aspect ratios and keeps all elements strictly inside `[0..720] x [0..405]`.

### Vertical zones and outer margins

Empirical measurements across widescreen consulting slides lock the page into three vertical bands separated by full-width hairline rules:

| Vertical band | Corpus median (`13.3333" x 7.5"`) | Compiler snap (`960 x 540 pt`) | Google Slides (`720 x 405 pt`) | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| Outer left / right margin | `0.60"` (`43.2 pt`, `4.5%`) | `40.0 pt` (`0.556"`) | `30.0 pt` | Clean lateral whitespace (`880.0 pt` usable width) |
| Eyebrow kicker | `0.22" - 0.30"` (`16 - 22 pt`) | `y = 13.0 pt`, `h = 13.0 pt` | `y = 9.75 pt`, `h = 9.75 pt` | Uppercase section or workstream breadcrumb |
| Action title | `0.30" - 1.25"` (`22 - 90 pt`) | `y = 18.0 - 27.0 pt`, `h = 52 - 60 pt` | `y = 13.5 - 20.25 pt` | 1 to 2 line answer-first governing takeaway |
| Header divider rule | `1.293"` (`93.1 pt`, `17.24%`) | `y = 84.0 pt` (`0.75 pt` rule) | `y = 63.0 pt` (`0.56 pt` rule) | Full-width separator below the action title |
| Lead subtitle (optional) | `1.35" - 1.55"` (`97 - 112 pt`) | `y = 89.0 pt`, `h = 18.0 pt` | `y = 66.75 pt`, `h = 13.5 pt` | Scope qualifier or analytical frame |
| Content zone | `1.46" - 6.75"` (`105 - 486 pt`) | `y = 94.0` (or `112.0`) to `496.0 pt` | `y = 70.5` (or `84.0`) to `372.0 pt` | Exhibits, columns, diagrams, or tables |
| Footer divider rule | `7.058"` (`508.2 pt`, `94.11%`) | `y = 503.0 pt` (`0.50 pt` rule) | `y = 377.25 pt` (`0.38 pt` rule) | Hairline separating content from citations |
| Source & slide number | `7.12"` (`512.6 pt`, `94.9%`) | `y = 506.0 pt`, `h = 20.0 pt` | `y = 379.5 pt`, `h = 15.0 pt` | Bottom-left `Source:` and bottom-right page numeral |

### 12-column horizontal presets

With `0.60"` (`43.2 pt`) corpus margins and `0.20"` (`14.4 pt`) column gutters across `13.3333"`, one grid unit equals `0.8278"`. All content containers snap to integer column spans summing to 12:

| Layout preset | Column spans | Token x-positions (`in`) | Token widths (`in`) | Primary use cases |
| :--- | :--- | :--- | :--- | :--- |
| `1_col` (`12`) | `[12]` | `[0.60]` | `[12.1333]` | Full-width waterfall, Marimekko, Gantt, comparison table |
| `2_col_equal` (`6+6`) | `[6, 6]` | `[0.60, 6.7667]` | `[5.9667, 5.9667]` | Side-by-side comparisons, 2x2 matrix, From->To shift |
| `2_col_35_65` (`4+8`) | `[4, 8]` | `[0.60, 4.7111]` | `[3.9111, 8.0222]` | Left narrative synthesis + right quantitative exhibit |
| `2_col_65_35` (`8+4`) | `[8, 4]` | `[0.60, 8.8222]` | `[8.0222, 3.9111]` | Primary chart exhibit + right 4-column insight panel |
| `3_col` (`4+4+4`) | `[4, 4, 4]` | `[0.60, 4.7111, 8.8222]` | `[3.9111, 3.9111, 3.9111]` | Three strategic pillars, three-horizon plans |
| `4_col` (`3+3+3+3`) | `[3, 3, 3, 3]` | `[0.60, 3.6833, 6.7667, 9.85]` | `[2.8833]` each | Four-metric KPI strip, four-stage process columns |

When a layout needs 5 equal columns (`2+2+2+2+2` logical split), divide usable width equally across 5 containers with standard gutters (`(usable_w - 4 * gutter) / 5`).

## 2. Color system and adaptive theme presets

Analytical slides default to a crisp white background (`#FFFFFF`) so charts and data remain legible in boardrooms and printouts. Reserve the dark anchor color (`#051C2C` in `mckinsey_classic`) for dark covers, chapter dividers, and dark accent headers.

To match a user's brand, industry topic, or reference PDF without breaking McKinsey visual restraint, override the three core color roles (`dark_anchor`, `focal_accent`, `secondary_accent`) via `--palette`, `meta.palette`, `meta.colors`, or `--tokens`. The compiler derives light tints (`surface_tint`, `table_highlight`), on-dark accents, and 6-step sequential ramps automatically while locking baseline comparison bars in muted grays (`#C5CED8`, `#94A3B8`).

| Preset key | Dark anchor | Focal accent | Secondary accent | Source & best-fit domains |
| :--- | :--- | :--- | :--- | :--- |
| `mckinsey_classic` | `#051C2C` | `#2251FF` | `#00A9F4` | Default corporate strategy, M&A, general consulting |
| `bold_vibrant` | `#0A2540` | `#007BFF` | `#FF6F00` | My Presentation Designer: startup pitches, sales, high-energy talks |
| `minimalist_monochrome` | `#222222` | `#555555` | `#888888` | My Presentation Designer: clean corporate, audit, legal, data-heavy decks |
| `blue_white_pop_red` | `#002B5B` | `#E63946` | `#3FA9F5` | My Presentation Designer: financial reports, government, authoritative pitches |
| `soft_pastels` | `#2D3A3A` | `#5E9E89` | `#C285A8` | My Presentation Designer: workshops, wellness, education, collaboration |
| `earth_tones` | `#2E4600` | `#486B00` | `#7D4427` | My Presentation Designer: ESG, sustainability, agriculture, organic brands |
| `black_yellow_impact` | `#000000` | `#B89500` | `#FFD60A` | My Presentation Designer: safety, urgent CTAs, high-impact executive alerts |
| `ocean_blues_greens` | `#004D4D` | `#007F7F` | `#00CED1` | My Presentation Designer: tech, science, healthcare, environmental strategy |
| `luxury_gold_navy` | `#0A1172` | `#B8860B` | `#FFD700` | My Presentation Designer: luxury launches, private wealth, board galas |
| `modern_gradient` | `#4B0082` | `#9400D3` | `#FF007F` | My Presentation Designer: consumer apps, AI/tech launches, youth brands |
| `neutral_bold_accent` | `#333333` | `#FF5733` | `#666666` | My Presentation Designer: marketing reports, operations, balanced focus |
| `ocean_blue_serenity` | `#03045E` | `#0077B6` | `#00B4D8` | Coolors Popular PowerPoint: enterprise SaaS, banking, consulting scale |
| `watermelon_sorbet` | `#073B4C` | `#118AB2` | `#EF476F` | Coolors Popular PowerPoint: growth, consumer tech, vibrant case comps |
| `autumn_harvest` | `#202C39` | `#D87236` | `#F29559` | Coolors Popular PowerPoint: industrials, real estate, logistics, energy |
| `mint_chocolate` | `#414535` | `#618985` | `#C19875` | Coolors Popular PowerPoint: CPG, F&B, retail, hospitality, sustainability |
| `oceanic_blue_symphony` | `#21295C` | `#1C77C3` | `#397F7F` | Coolors Popular PowerPoint: fintech, telecom, healthcare, policy |
| `monochrome_chic_bliss` | `#251F1B` | `#EB5757` | `#F28D5A` | Coolors Popular PowerPoint: retail, media, brand strategy, executive pitches |
| `retro_lizard_groove` | `#75485E` | `#007EA7` | `#ED7D31` | Coolors Popular PowerPoint: multi-category infographics, portfolio comparisons |
| `java_ocean_breeze` | `#001B2E` | `#0F8B8D` | `#E49273` | Coolors Popular PowerPoint: regional strategy, maritime, climate tech |

### Bahasa Indonesia, Key Takeaways, and Bottom Progress Bar

- **Bahasa Indonesia mode (`meta.language: "id"` / `--language id`):** Localizes `Source:` citations to `Sumber:` and guides action titles (`<= 15` words) and narrative copy into crisp Indonesian business prose while keeping all consulting frameworks, diagram labels, and standard financial terms in English (`EBITDA`, `CAGR`, `TAM/SAM/SOM`, `Porter's Five Forces`, `SWOT/TOWS`, `Business Model Canvas`, `MECE`, `Waterfall`, `Marimekko`, `KPI`, `ROI`, `Key Takeaways`).
- **Key Takeaways strip (`key_takeaway` / `key_takeaways`):** Add a concise synthesis strip at the end of each section or subsection and on dense analytical exhibits. The compiler docks the left-accented `KEY TAKEAWAY` bar cleanly above the footer and shrinks the body rect automatically to prevent overlap.
- **Bottom section progress bar (`meta.sections` + `section`):** Provide `meta.sections` (or include `section_divider` slides for automatic inference) so every content slide renders a slim segmented progress bar along the bottom edge (`y = 518..536 pt` in PowerPoint, `388.5..402 pt` in Google Slides) highlighting the viewer's current section.

| Semantic role | Token path | Hex | Usage rule |
| :--- | :--- | :--- | :--- |
| Light slide canvas | `colors.backgrounds.canvas_light` | `#FFFFFF` | Default background for all analytical and diagram slides |
| Dark slide canvas | `colors.backgrounds.canvas_dark` | `#051C2C` | `cover_dark`, left split of `section_divider`, dark table headers |
| Muted insight panel | `colors.backgrounds.canvas_tinted` | `#E6E6E6` | Right-hand implication panels and current-state contrast bands |
| Subtle card fill | `colors.backgrounds.card_bg` | `#F4F6F9` | Standard pillar cards, non-focal quadrant containers, forecast shading |
| Focal tint surface | `colors.backgrounds.callout_bg` | `#EEF4FF` | Governing-thought banners, highlighted table columns, target-state cards |
| Primary title ink | `colors.text.primary` | `#051C2C` | Action titles, section headers, KPI labels (`#000000` allowed in print mode) |
| Primary body ink | `colors.text.body` | `#1F2937` | Level-1 bullets, table cells, narrative prose |
| Secondary ink | `colors.text.secondary` | `#4B5563` | Subtitles, axis labels, supporting descriptions |
| Muted / footnote ink | `colors.text.muted` | `#64748B` | Unit subtitles, `Source:` citations, slide numbers |
| Inverse text on dark | `colors.text.on_dark` | `#FFFFFF` | Primary text on `#051C2C` or `#2251FF` fills (`#C5CED8` for muted captions) |
| Focal electric blue | `colors.accents.primary` | `#2251FF` | Primary thesis series, focal column/quadrant border, active badges |
| Deep corporate navy | `colors.accents.deep_navy` | `#051C2C` | Anchor totals, primary historical bars, Harvey Ball wedges |
| Royal blue | `colors.accents.royal_blue` | `#061F79` | Sequential step 2, waterfall subtotals (`#0A3161` companion) |
| Bright cyan | `colors.accents.cyan` | `#00A9F4` | Secondary focal series, hero numbers on dark slides, stage 4 chevrons |
| Muted chart gray | `colors.chart_palettes.focal_vs_muted.muted_primary` | `#C5CED8` | Historical baselines, non-focal peer bars (`#94A3B8` for secondary peers) |
| Subtle grid / rule | `colors.chart_palettes.focal_vs_muted.muted_light` | `#E2E8F0` | Gantt period lines and faint reference rules |
| Hairline border | `colors.chart_palettes.borders_and_rules.card_border` | `#D0D7DE` | `0.5 pt` table horizontal row borders, `0.75 pt` card outlines, footer rule |
| Positive / gain | `colors.accents.positive` | `#0F766E` | Positive delta pills (`#E6F4F1` fill). Waterfall positive steps use `#2251FF` |
| Negative / loss | `colors.accents.negative` | `#C0392B` | Negative waterfall steps and risk pills (`#FDECEC` fill) |
| Warning / watch | `colors.accents.warning` | `#B45309` | Watch-status pills (`#FEF3C7` fill) |

### Mandatory restraint rules

1. Never apply drop shadows, glow effects, 3D bevels, or reflections to any shape, card, chart, or text frame.
2. Never apply decorative gradients. Flat solid fills paired with `0.5 pt` to `1.5 pt` rules define every boundary.
3. Limit saturated accent colors (`#2251FF` and `#00A9F4`) to the data points or options that carry the slide's argument. Keep peer benchmarks and prior-period context in `#C5CED8`, `#94A3B8`, or `#051C2C`.
4. Maintain WCAG AA text contrast (`>= 4.5:1` for body text, `>= 3.0:1` for `18 pt+` display text). Switch data labels automatically to `#FFFFFF` on `#051C2C`, `#061F79`, `#2251FF`, and `#C0392B` fills, and use `#051C2C` on `#AAE6F0`, `#C5CED8`, `#EEF4FF`, and `#F4F6F9` fills.

## 3. Dual typography hierarchy

McDecksey pairs a high-contrast serif display face (for titles and hero numerals) with a clean grotesque sans-serif face (for headers, body text, exhibits, and footnotes):

- **Universal stack (`--font-mode universal`, default):** `Georgia` (display serif) + `Arial` (body sans). Pre-installed across Windows PowerPoint, macOS PowerPoint, and Google Slides, guaranteeing identical line breaks without missing-font reflow.
- **Brand stack (`--font-mode brand`):** `Bower` (display serif) + `McKinsey Sans` (body sans). Enable only when licensed brand fonts exist on the target workstation.

| Hierarchy role | Family slot | PPTX (`960x540`) | GSlides (`720x405`) | Weight | Line spacing | Budget (max lines / chars per line) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `cover_title` | `display_serif` | `40.0 pt` (`36-44`) | `30.0 pt` | Bold | `1.15x` | `3` lines / `42` chars |
| `cover_subtitle` | `body_sans` | `16.0 pt` | `12.0 pt` | Regular | `1.25x` | `2` lines / `72` chars |
| `eyebrow_kicker` | `body_sans` | `8.5 pt` (UPPER) | `6.38 pt` | Bold | `1.15x` | `1` line / `60` chars |
| `action_title` | `display_serif` | `20.5 - 24.0 pt` | `15.4 - 18.0 pt` | Bold | `1.14 - 1.18x` | `2` lines / `82` chars (`<= 145` total) |
| `subtitle_lead` | `body_sans` | `11.5 - 12.5 pt` | `8.6 - 9.4 pt` | Regular | `1.22x` | `2` lines / `105` chars |
| `section_header` | `body_sans` | `13.5 - 14.5 pt` | `10.1 - 10.9 pt` | Bold | `1.20x` | `2` lines / `48` chars |
| `body_primary` | `body_sans` | `11.0 pt` | `8.25 pt` | Regular | `1.22x` | `3` lines per bullet / `76` chars |
| `body_secondary` | `body_sans` | `9.5 pt` | `7.12 pt` | Regular | `1.20x` | `3` lines / `86` chars |
| `kpi_hero_number` | `display_serif` | `38.0 pt` (`32-44`) | `28.5 pt` | Bold | `1.08x` | `1` line / `12` chars |
| `kpi_label` | `body_sans` | `11.0 pt` | `8.25 pt` | Bold | `1.20x` | `2` lines / `36` chars |
| `chart_title` | `body_sans` | `12.5 pt` | `9.38 pt` | Bold | `1.18x` | `2` lines / `72` chars |
| `chart_subtitle_unit` | `body_sans` | `9.5 pt` | `7.12 pt` | Regular | `1.18x` | `1` line / `84` chars |
| `chart_axis_label` | `body_sans` | `9.0 pt` | `6.75 pt` | Regular | `1.12x` | `2` lines / `18` chars |
| `chart_data_label` | `body_sans` | `9.5 pt` | `7.12 pt` | Bold | `1.08x` | `1` line / `10` chars |
| `table_header` | `body_sans` | `9.5 - 10.0 pt` | `7.1 - 7.5 pt` | Bold | `1.18x` | `2` lines / `24` chars |
| `table_cell` | `body_sans` | `9.0 - 9.5 pt` | `6.75 - 7.1 pt` | Regular | `1.20x` | `2` lines / `38` chars |
| `diagram_node_title` | `body_sans` | `10.5 pt` | `7.88 pt` | Bold | `1.18x` | `2` lines / `32` chars |
| `diagram_node_body` | `body_sans` | `8.5 - 9.0 pt` | `6.4 - 6.75 pt` | Regular | `1.20x` | `4` lines / `42` chars |
| `footnote_source` | `body_sans` | `8.0 pt` | `6.0 pt` | Regular | `1.15x` | `1` line (`<= 2`) / `140` chars |
| `slide_number` | `body_sans` | `8.5 - 9.0 pt` | `6.4 - 6.75 pt` | Bold/Reg | `1.00x` | `1` line / `4` chars (right-aligned) |

Action titles auto-fit down to a hard floor of `13.5 pt` on dense headlines so text never crosses the `y = 84.0 pt` header divider rule. Body text on `960 x 540 pt` must never drop below `8.0 pt`.

## 4. Storyline architecture and executive discipline

1. **Pyramid Principle:** Structure every deck top-down. Lead with the governing conclusion, then group supporting arguments into Mutually Exclusive, Collectively Exhaustive (MECE) chapters. Reading only the action titles in sequence must tell the full story without opening any exhibit (horizontal flow). Every chart, bullet, and callout on a slide must prove that slide's action title (vertical flow).
2. **Action-Title-First:** Write every content slide's `action_title` as a complete, quantified sentence stating the takeaway and mechanism.
   - Weak topic label: `Regional Grid Capex Overview (2024-2030)`
   - Valid action title: `Grid-edge investments outpace legacy utility capex by more than 4x through 2030`
3. **Slide 2 Executive Summary:** Any presentation with 5 or more slides places `executive_summary` on Slide 2 immediately after the cover. Slide 2 presents the single `governing_thought` callout banner above 3 to 4 numbered synthesis rows, each anchored by a headline metric and concise proof bullets.
4. **One analytical unit per slide:** Restrict each slide to one primary claim backed by one primary exhibit (a chart with an insight rail, a diagram, a comparison table, or a structured multi-column synthesis). Split two competing exhibits onto separate slides.
5. **Mandatory `Source:` footnote discipline:** Every content slide (`executive_summary` through `comparison_table`) must display a bottom-left `Source:` line below the `0.5 pt` footer hairline. Name the primary dataset, filing, or model (`Source: FERC Form 1 filings; Team analysis`). Use `footnote` before the pipe separator when defining scope exclusions or methodology notes.

## 5. Reproduction-grade chart geometry (9 types)

All charts strip out chart-area outer borders and vertical gridlines. When `direct_data_labels` are active (the default), suppress horizontal gridlines and redundant Y-axis tick scales so only the `0.75 pt` `#64748B` X-axis baseline anchors the bars. Place exhibit metadata top-left above the plot: `Exhibit N` label, bold `chart_title`, and regular muted `unit_subtitle` stating currency, units, and scope.

1. **`clustered_column`:** Set category gap width to `85%` and intra-cluster overlap to `-15%`. Color peer or historical series `#C5CED8` and the focal series `#2251FF` (or `#051C2C`). Center direct value labels `3 to 4 pt` above each bar top. When `cagr_bridge` is supplied (`from_index`, `to_index`, `label`), draw a sloped `1.25 pt` `#051C2C` arrow clearing the highest intermediate bar by at least `18 pt`, interrupted at its midpoint by a crisp oval pill (`#FFFFFF` fill, `1.25 pt` `#051C2C` border, `9.5 pt` bold text such as `+14.2% CAGR`).
2. **`stacked_column`:** Separate vertical stack segments with `0.5 to 0.75 pt` `#FFFFFF` strokes. Center direct data labels inside segments tall enough to hold text (`>= 14 pt` height) using auto-contrasted `#FFFFFF` or `#051C2C` ink. Render bold column sums (`show_totals: true`) directly above the top segment of every bar. Support the same top-spanning `cagr_bridge` arrow and oval badge above the column totals.
3. **`100_stacked_column`:** Normalize each column's vertical stack to `100%` height to expose mix shifts over time or across regions. Format internal labels as integer shares (`38%`). When `column_totals` are provided (for example, `["$83B", "$185B"]`), center each total label in `9.5 pt` bold `#051C2C` above the `100%` top edge.
4. **`horizontal_bar`:** Order categories from top to bottom by rank or logical sequence. Right-align or left-align category labels cleanly to the left of the vertical `0.75 pt` baseline, place direct values `4 pt` past each bar tip, color `highlight_indices` in `#2251FF`, and optionally align a right-hand `annotations` column (`header` + `values`) displaying 5-year CAGRs or margin deltas.
5. **`line`:** Draw series trajectories at `2.25 pt` stroke width with `6.0 pt` circular markers (`#2251FF` or `#051C2C` solid for focal series, `#94A3B8` dashed for peer benchmarks). When `forecast_start_index` is set, shade the plot background from that category onward in `#F4F6F9`, draw a `0.75 pt` dashed vertical boundary line, and place an uppercase `FORECAST` caption at the top of the shaded band.
6. **`donut`:** Use a `55%` inner hole diameter with `0.75 pt` `#FFFFFF` slice separators. Place the aggregate metric (`center_kpi.value` in bold serif + `center_kpi.label` in muted sans) dead-center inside the ring so executives read both total envelope and slice shares in one glance.
7. **`waterfall`:** Compute exact vector coordinates identically for PowerPoint and Google Slides. Ground `type: "total"` opening and closing pillars (`#051C2C`) and intermediate `type: "subtotal"` pillars (`#0A3161`) on the `y = 0` baseline (`0.75 pt` `#64748B`). Float `type: "delta"` bars from the prior running total to the new running total (`#2251FF` for positive additions, `#C0392B` for negative deductions), prefix delta labels with explicit `+` or `-` signs, and join consecutive bar corners with `0.75 pt` `#8A99A8` dashed horizontal connector lines. Support an optional top-spanning orthogonal `delta_bracket` with downward arrowheads and a centered oval summary pill (`+$225M (+54%)`).
8. **`marimekko`:** Scale each column's horizontal width proportionally to `width_value` across the plot width (with `1.5 pt` white inter-column gaps) and stack each column's segments vertically to `100%` (`0.75 pt` `#FFFFFF` borders). Print `total_label` centered above each column, print category names + widths along the bottom baseline, and place `Name (XX%)` inside segments whose rendered height is at least `14 pt` (suppressing labels on thin slivers to prevent overlap).
9. **`scatter_quadrant`:** Frame the plot with L-shaped `0.75 pt` `#64748B` X and Y axes (`x_range`, `y_range`). Draw `0.75 pt` `#94A3B8` dashed median reference crosshairs at `x_median` and `y_median`. Anchor uppercase/bold `quadrant_labels` (`top_left`, `top_right`, `bottom_left`, `bottom_right`) in the four corners, scale bubble diameters (`10 to 36 pt`) by square-root area of `size` with a `1.0 pt` `#FFFFFF` halo border, and offset point text labels outside bubbles with collision avoidance.

## 6. Reproduction-grade diagram geometry (14 archetypes)

1. **`diagram_process_chevrons`:** Lay out 3 to 6 interlocking pentagon chevron headers (`0.72"` / `52 pt` tall, `0.14` tip depth ratio, `0.08"` / `6 pt` gap) colored across the sequential navy-to-cyan ramp (`#051C2C`, `#0A3161`, `#1642B8`, `#2251FF`, `#00A9F4`). Align an activity card (`#F4F6F9` fill, `0.75 pt` `#D0D7DE` border) directly beneath each chevron containing stage bullets and a bottom deliverable pill. Span 1 to 2 full-width horizontal `enablers` bars across the base of the content zone.
2. **`diagram_issue_tree`:** Lay out 2 to 4 hierarchical MECE columns left-to-right under optional bold `level_headers`. Allocate vertical space proportionally to each subtree's leaf count so sibling nodes never collide, and center parent nodes vertically across the span of their children. Connect `parent.right` to `child.left` via three-segment orthogonal elbow connectors (`1.0 pt` `#64748B`: horizontal to midpoint X, vertical trunk across children, horizontal branch into each child). Render right-aligned `metric` badges inside leaf cards and outline `highlight: true` value drivers in `#2251FF`.
3. **`diagram_matrix_2x2`:** Reserve a left Y-axis strip and bottom X-axis strip with `1.25 pt` `#051C2C` arrowed spines and `low` / `high` endpoint qualifiers. Divide the remaining plot into four equal quadrant containers separated by `0.14"` (`10 pt`) gutters. Style `highlight: true` quadrants in `#EEF4FF` with a `1.25 pt` `#2251FF` border (peers use `#F4F6F9` with `#D0D7DE` border). Support both bulleted quadrant `items` and coordinate-positioned `plotted_items` badges (`x, y` normalized `0..100`).
4. **`diagram_layered_stack`:** Stack 2 to 5 horizontal architecture or operating-model bands top-to-bottom (`0.12"` / `8.5 pt` vertical gap). Each band carries a left header block (`name` + `subtitle`) and an equal-width horizontal row of nested `modules` cards (`title` + `detail`). When `left_rail` or `right_rail` is specified, flank the central stack with full-height vertical governance rails (`#051C2C` or `#EEF4FF`) for cross-cutting security, compliance, or API standards.
5. **`diagram_transformation_shift`:** Pair current-state (`FROM`) and target-state (`TO`) operating models across 3 to 6 horizontal dimension rows. Allocate optional dimension labels on the left, muted `#F4F6F9` current-state cards in the `From` column, centered `#2251FF` directional chevron arrows across the seam, and `#EEF4FF` target-state cards (`3 pt` `#2251FF` left accent bar + right-aligned `impact` pill) in the `To` column.
6. **`diagram_gantt_roadmap`:** Render a dark `#051C2C` timeline header row with `1` workstream label column, `N` equal `periods` columns, and an optional right `Owner / Status` column. Draw `0.5 pt` `#E2E8F0` vertical period gridlines and `0.5 pt` `#D0D7DE` horizontal workstream dividers. Plot phase `bars` across fractional `[start, end]` coordinates (`#2251FF` for `highlight: true`, `#051C2C` / `#0A3161` for core phases), overlay rotated diamond shapes (`◆`) for `milestones`, draw an optional dashed `#C0392B` vertical `today_at` line, and render status pills (`On Track`, `Watch`, `In Progress`) in the owner column.
7. **`diagram_porters_five_forces`:** Arrange 5 equal boxes in a cruciform topology (`new_entrants` top, `substitutes` bottom, `suppliers` left, `buyers` right, `rivalry` center highlighted). Draw `1.75 pt` inward arrows from the four outer boxes to `rivalry`, place `HIGH`/`MED`/`LOW` rating pills in each box's top-right corner, and optionally span a dark `synthesis` verdict bar across the bottom.
8. **`diagram_matrix_3x3`:** Render a 3x3 cell grid framed by `1.25 pt` arrowed X and Y axes (`Low -> Medium -> High`) plus an optional right-hand `sidebar` (`36%` width) for mitigation actions. In `ge_mckinsey` mode, shade the top-right 3 cells as `INVEST / GROW`, the diagonal 3 as `SELECTIVITY`, and the bottom-left 3 as `HARVEST / DIVEST`. In `risk_heatmap` mode, shade cells semantically (`positive_bg`, `warning_bg`, `negative_bg`) and place `items` badges inside target cells.
9. **`diagram_tam_sam_som`:** Place 3 bottom-tangent concentric circles (`TAM`, `SAM`, `SOM`) in the left `42%` width (`surface_tint`, mid-blend, and focal accent fill) with `0.9 pt` dashed horizontal leader arrows pointing to 3 vertically aligned right-hand valuation cards showing dollar/unit size, share, and bottom-up formula logic.
10. **`diagram_funnel`:** Stack centered tapering stage bars (`100%` down to `36%` width) across the middle `44%` width using the sequential ramp, flanked by left-hand stage conversion `%` badges (`14%` width) and right-hand aligned driver/bottleneck cards (`34%` width) joined by dashed horizontal ticks.
11. **`diagram_swot_tows`:** Frame a 2x2 grid (`Strengths`, `Weaknesses`, `Opportunities`, `Threats`) with `HELPFUL` / `HARMFUL` top banners and `INT` / `EXT` left labels, colored top accent bars, and an optional bottom row of `TOWS` actionable strategy cards (`SO`, `WO`, `ST`, `WT`).
12. **`diagram_business_model_canvas`:** Render the canonical 9-block Osterwalder grid: 5 equal upper columns (`67%` height, splitting columns 2 and 4 vertically into `Key Activities`/`Key Resources` and `Customer Relationships`/`Channels`, and highlighting center `Value Propositions`) above 2 equal bottom columns (`Cost Structure` and `Revenue Streams`).
13. **`diagram_fishbone`:** Place a dark rounded `PROBLEM / EFFECT` head box on the right (`19%` width) fed by a `2.5 pt` horizontal central spine arrow. Arrange 4 to 6 category cause cards symmetrically above and below the spine and connect each card to the spine with an angled `1.4 pt` rib arrow.
14. **`diagram_hub_and_spoke`:** Center a dark rounded hub node (`152 x 84 pt`) surrounded radially by 4 to 8 satellite cards (`nodes`), joined by edge-clipped `LineIR` spokes that terminate cleanly at card borders without crossing text. Suitable for McKinsey 7S, stakeholder maps, and ecosystem architectures.

## 7. Consulting tables and vector Harvey Balls

1. **Horizontal-only borders:** Omit all vertical cell borders (`vertical_borders: false`). Separate rows with `0.5 pt` `#D0D7DE` horizontal hairlines.
2. **Header styles:** `header_style: "dark"` fills the header row with `#051C2C` (`#2251FF` on highlighted focal columns) and bold `#FFFFFF` labels. `header_style: "minimal"` uses `#FFFFFF` fill, bold `#051C2C` text, and a `1.5 pt` `#051C2C` bottom border.
3. **Alignment and focal shading:** Left-align text attributes, right-align numeric and currency/percentage columns automatically, and center Harvey Balls and status pills. Shade `highlight_cols` and `highlight_rows` in `#EEF4FF` with bold `#051C2C` values, and alternate standard rows with subtle `#F8FAFC` zebra fills.
4. **Geometric vector Harvey Balls:** Never rely on font glyphs for Harvey Balls. Whenever a cell specifies `"harvey:0"`, `"harvey:25"`, `"harvey:50"`, `"harvey:75"`, `"harvey:100"`, Unicode `○ ◔ ◑ ◕ ●`, or `{"harvey": 75}`, emit a native vector circle (`1.1 pt` `#051C2C` stroke, `#FFFFFF` fill, `#2251FF` in highlighted columns) overlaid with a clockwise `pie` wedge starting at 12 o'clock (`270 deg` OOXML start angle, `90/180/270 deg` sweep, solid filled ellipse at `100%`). Append an automatic 5-step Harvey Ball legend below the table unless `harvey_legend: false` is set.
5. **Status pills and takeaway bar:** Cells containing `{"pill": "Defend", "tone": "positive"}` or `"pill:Critical|negative"` render centered rounded-rectangle pills (`positive`, `negative`, `warning`, `neutral`, `accent`). An optional bottom `takeaway` banner synthesizes the table's conclusion above the footer rule.

## 8. Flexible storyline flows and prompt-to-archetype mapping

Honor the user's explicit slide outline, slide count, and rubric order first. When the prompt is open-ended, choose between two adaptable narrative arcs:

- **Executive Brief Arc:** `cover_dark` -> `executive_summary` -> `kpi_metric_callouts` / `chart_exhibit` evidence -> `diagram_*` strategic framework -> `diagram_gantt_roadmap` -> `comparison_table` / `cover_light`.
- **Case Competition Pitch Arc:** `cover_dark` -> `executive_summary` (Answer-First Recommendation) -> `diagram_fishbone` / `diagram_funnel` (Problem & Root Cause) -> `diagram_tam_sam_som` + `diagram_porters_five_forces` / `diagram_swot_tows` (Market & Competitive Analysis) -> `comparison_table` / `diagram_matrix_2x2` (Options Evaluation) -> `diagram_business_model_canvas` / `diagram_hub_and_spoke` (Target Strategy & Operating Model) -> `waterfall` / `chart_exhibit` (Financial Impact) -> `diagram_gantt_roadmap` + `diagram_matrix_3x3` (Implementation & Risk Mitigation).

Use this lookup table to map any analytical intent to the exact McDecksey archetype and exhibit configuration, regardless of industry or subject matter.

| Analytical intent / user prompt pattern | Recommended `archetype` | `chart.type` / layout variant | Key structural features to populate |
| :--- | :--- | :--- | :--- |
| Opening deck title slide (executive / board tone) | `cover_dark` | `1_col` (`#051C2C` dark) | `kicker`, serif `title`, `subtitle`, client/date `metadata` |
| Clean print-friendly cover or appendix title slide | `cover_light` | `1_col` (`#FFFFFF` light) | Left navy/blue rule, `kicker`, `title`, `subtitle`, `metadata` |
| Chapter transition or multi-section agenda update | `section_divider` | `2_col_35_65` split | `section_number` (`01`), `section_title`, full `agenda` with `active: true` |
| Slide 2 overall synthesis / board decision brief | `executive_summary` | `1_col` banner + 3-4 rows | `governing_thought` banner + numbered `pillars` with `metric` & `bullets` |
| Top-line scorecard / 3-5 headline impact numbers | `kpi_metric_callouts` | `3_col` or `4_col` strip | `metrics` (`value`, `unit`, `delta`, `description`) + `lower_takeaway` |
| Multi-year growth comparison across 2-3 series | `chart_exhibit` | `clustered_column` + `right` insights | Muted baseline vs `focal: true` series + `cagr_bridge` arrow |
| Revenue, cost, or capacity build by business line | `chart_exhibit` | `stacked_column` + `right` insights | `show_totals: true` + `cagr_bridge` + right `callout_metric` |
| Mix shift (regional, channel, cohort share = 100%) | `chart_exhibit` | `100_stacked_column` + `bottom` insights | Percentage shares summing to 100 + `column_totals` on top |
| Ranked league table, survey scores, profit pools | `chart_exhibit` | `horizontal_bar` + `right` insights | Sorted `categories`, `highlight_indices`, right `annotations` column |
| Trajectory vs benchmark with multi-year forecast | `chart_exhibit` | `line` + `right` insights | `forecast_start_index` shaded zone, `focal: true` vs `dashed: true` peer |
| Capital envelope, budget split, or share of total | `chart_exhibit` | `donut` + `right` insights | `center_kpi` total envelope + 3-6 `segments` with 1 focal slice |
| P&L walk, EBITDA bridge, headcount or variance walk | `chart_exhibit` | `waterfall` (`insight_position: "none"`) | Anchor `total` pillars, signed `delta` steps, `subtotal`, `delta_bracket` |
| Two-dimensional market map (segment size x share) | `chart_exhibit` | `marimekko` (`insight_position: "none"`) | Proportional `width_value` columns, 100% `segments`, `total_label` |
| Portfolio diagnostic (growth vs margin x revenue) | `chart_exhibit` | `scatter_quadrant` + `right` insights | `x_median`/`y_median` crosshairs, `quadrant_labels`, sized `points` |
| 2-5 strategic pillars, workstreams, or regional cards | `multi_column` | `layout: "4+4+4"`, `"6+6"`, or `"4+8"` | Column `kpi`, `bold_prefix` bullets, `callout`, or nested `chart`/`table` |
| End-to-end value chain, stage-gate, or workflow | `diagram_process_chevrons` | 3-6 stages + bottom enablers | `stages` (`number`, `title`, `duration`, `items`, `deliverable`), `enablers` |
| Root-cause diagnosis, ROIC tree, MECE lever breakdown | `diagram_issue_tree` | 2-4 level left-to-right tree | `level_headers`, nested `root.children`, `highlight: true`, leaf `metric` |
| Initiative prioritization (impact vs readiness / risk) | `diagram_matrix_2x2` | 2x2 quadrants + plotted pills | Arrowed `x_axis`/`y_axis`, 4 `quadrants`, optional `plotted_items` |
| Tech stack, target operating model, platform layers | `diagram_layered_stack` | Horizontal bands + side rails | `layers` with `modules`, optional `left_rail` & `right_rail` governance |
| Operating model transition (legacy vs target) | `diagram_transformation_shift` | `From -> To` rows | `dimension`, muted `from_*` card, chevron arrow, accented `to_*` + `impact` |
| Multi-quarter implementation plan or M&A PMI schedule | `diagram_gantt_roadmap` | Workstreams x periods | `periods`, `today_at`, `workstreams` (`bars`, `milestones`, `owner`, `status`) |
| Industry attractiveness and competitive forces | `diagram_porters_five_forces` | Cruciform 5-box + arrows | `new_entrants`, `suppliers`, `rivalry`, `buyers`, `substitutes` (`rating`, `bullets`), `synthesis` |
| Portfolio allocation (GE-McKinsey) or Risk & Mitigation | `diagram_matrix_3x3` | 9-box grid + optional sidebar | `mode` (`ge_mckinsey` \| `risk_heatmap`), `items`, optional `sidebar` mitigations |
| Bottom-up market sizing (TAM / SAM / SOM) | `diagram_tam_sam_som` | Concentric circles + cards | `tiers` (`code`, `title`, `value`, `share`, `formula`) |
| Conversion funnel, sales pipeline, M&A screening | `diagram_funnel` | Tapering bars + % badges | `stages` (`label`, `metric`, `conversion`, `tone`, `driver`) |
| Internal/external positioning + strategic actions | `diagram_swot_tows` | 2x2 SWOT + TOWS strip | `strengths`, `weaknesses`, `opportunities`, `threats`, optional `tows` |
| Business model design & unit-economics blueprint | `diagram_business_model_canvas` | 9-block Osterwalder grid | `blocks` (`key_partners`, `value_propositions`, `revenue_streams`, etc.) |
| Root-cause analysis / operational bottleneck breakdown | `diagram_fishbone` | Spine + 4-6 cause branches | `effect`, `categories` (`name`, `causes`) |
| Organizational alignment (7S) or stakeholder ecosystem | `diagram_hub_and_spoke` | Central hub + 4-8 satellites | `center` (`title`, `detail`), `nodes` (`category`, `title`, `detail`, `highlight`) |
| Vendor RFP scoring, feature parity, option evaluation | `comparison_table` | Horizontal-only matrix | `highlight_cols`, `harvey:0..100` balls, `{pill, tone}` badges, `takeaway` |
