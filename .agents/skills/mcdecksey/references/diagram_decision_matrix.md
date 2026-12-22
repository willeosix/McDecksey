# Data-to-Framework Decision Matrix

Use this matrix before building `deck_spec.json` to map the user's raw data, notes, or case prompt to the strongest slide archetypes and charts. Present the recommended slide plan and 1 to 2 alternatives to the user for approval before compiling.

## 1. Quantitative data to chart selection

| Data pattern in user input | Primary chart (`chart_exhibit`) | Alternative |
| :--- | :--- | :--- |
| Opening value to closing value through positive/negative drivers (EBITDA bridge, cash flow, headcount) | `waterfall` | `stacked_column` |
| Two-dimensional market share or portfolio mix (width = market/revenue size, height = segment/margin mix) | `marimekko` | `100_stacked_column` |
| Two-metric trade-off across entities (utilization vs. cost, growth vs. margin, size = fleet/revenue) | `scatter_quadrant` | `diagram_matrix_2x2` |
| Ranked comparison across categories (regions, products, cost buckets, cities) | `horizontal_bar` | `clustered_column` |
| Time-series trajectory with historical actuals and forecast period | `line` (with `forecast_start_index`) | `clustered_column` |
| Part-to-whole composition across periods (revenue mix, capex mix) | `stacked_column` or `100_stacked_column` | `donut` |
| Single-period composition with central hero total | `donut` | `horizontal_bar` |

## 2. Qualitative and strategic content to diagram selection

| Strategic question or input structure | Primary archetype | Alternative |
| :--- | :--- | :--- |
| Upfront recommendation (SCR: Situation, Complication, Resolution) | `executive_summary` | `kpi_metric_callouts` |
| Industry attractiveness, supplier/buyer power, competitive threats | `diagram_porters_five_forces` | `comparison_table` |
| Root-cause problem breakdown across operational categories | `diagram_fishbone` | `diagram_issue_tree` |
| MECE value-driver decomposition or financial tree | `diagram_issue_tree` | `multi_column` |
| Market sizing from total addressable down to target capture | `diagram_tam_sam_som` | `chart_exhibit` (`stacked_column`) |
| Sales pipeline, screening drop-off, or customer conversion | `diagram_funnel` | `chart_exhibit` (`horizontal_bar`) |
| Internal strengths/weaknesses vs. external opportunities/threats + actions | `diagram_swot_tows` | `diagram_matrix_2x2` |
| End-to-end business model (partners, value prop, channels, unit economics) | `diagram_business_model_canvas` | `diagram_layered_stack` |
| Risk likelihood vs. impact, or GE-McKinsey 9-box portfolio | `diagram_matrix_3x3` | `diagram_matrix_2x2` |
| Option scoring, vendor comparison, or strategic trade-offs | `comparison_table` (with Harvey Balls & pills) | `diagram_matrix_2x2` |
| Organizational alignment (McKinsey 7S), stakeholder map, ecosystem | `diagram_hub_and_spoke` | `diagram_layered_stack` |
| Sequential phases, value chain steps, or operating workflow | `diagram_process_chevrons` | `diagram_gantt_roadmap` |
| Legacy-to-target operating model or strategic shift | `diagram_transformation_shift` | `multi_column` |
| Multi-quarter execution plan with owners and milestones | `diagram_gantt_roadmap` | `diagram_process_chevrons` |

## 3. Cross-domain university research & student use-case mapping

McDecksey adapts to any academic major or student deliverable. When a user provides a full research paper, report, PDF, or rough notes, extract the core argument and evidence first, then map sections using this table:

| Student use case or academic domain | Typical content in research doc | Recommended archetypes & charts |
| :--- | :--- | :--- |
| **Application / Startup Pitch Deck** | Problem, user pain, app screens, pricing, traction, team, roadmap | `cover_dark`, `executive_summary`, `product_showcase`, `diagram_tam_sam_som`, `pricing_tiers`, `logo_traction_wall`, `team_grid`, `closing_cta` |
| **STEM / Engineering / Computer Science** | System architecture, experimental benchmarks, latency/accuracy trade-offs, methodology pipeline | `diagram_layered_stack`, `diagram_process_chevrons`, `chart_exhibit` (`clustered_column` / `line` / `scatter_quadrant`), `comparison_table`, `kpi_metric_callouts` |
| **Social Sciences / Policy / Law / Economics** | Literature synthesis, root-cause factors, stakeholder map, policy trade-off matrix, survey breakdown | `diagram_fishbone`, `diagram_hub_and_spoke`, `diagram_matrix_2x2` or `diagram_matrix_3x3`, `chart_exhibit` (`100_stacked_column` / `horizontal_bar`), `quote_pullout` |
| **Group Assignments & Seminar Defenses** | Research question, literature gap, methodology steps, key findings, limitations & next steps | `executive_summary`, `diagram_issue_tree`, `diagram_process_chevrons`, `chart_exhibit`, `comparison_table`, `closing_cta` |
| **Student Organization / Club Analysis** | Org structure, member funnel/retention, SWOT/TOWS, event roadmap, budget bridge | `diagram_hub_and_spoke`, `diagram_funnel`, `diagram_swot_tows`, `diagram_gantt_roadmap`, `chart_exhibit` (`waterfall`) |

## 4. On-demand custom diagram protocol

If the user requests a framework or diagram that is not in the 22 built-in archetypes (for example: Ansoff Matrix, Value Chain, Kano Model, Blue Ocean Strategy Canvas, Kotter 8-Step, BCG Growth-Share Matrix, or Swimlane Architecture):

1. Search the web for visual reference examples of the requested framework.
2. Visually inspect at least one reference image using `read_file` or a browser screenshot so layout proportions, axis direction, and node hierarchy are verified rather than guessed.
3. Map the diagram geometry onto McDecksey's active color tokens (`bg_dark`, `accent_blue`, `accent_cyan`, `surface_tint`, `rule_subtle`) and 12-column `960 x 540 pt` grid (`720 x 405 pt` in Google Slides).
4. Keep shapes limited to Google Slides parity primitives (`rect`, `round_rect`, `ellipse`, `pentagon`, `chevron`, `diamond`, `right_arrow`, `pie`, `textbox`, `LineIR`).
5. Validate the compiled output with `--validate` and inspect the rendered slide image before delivering.
