---
name: mcdecksey
description: Builds flexible 16:9 strategy-consulting and business-case-competition slide decks for Microsoft PowerPoint (.pptx) and Google Slides (720x405 pt REST raw-batch and CLI JSON), with pre-build framework recommendation, 18 curated color presets, Bahasa Indonesia support, Key Takeaways strips, and bottom section progress bars. Use when turning prompts, case prompts, notes, financial models, or research into executive presentations, case-competition pitches, custom-colored decks, charts, or business-analysis diagrams.
---

# McDecksey Slide System

McDecksey is a standalone skill for strategy-consulting and business-case-competition slide decks. It extracts validated 16:9 design tokens from PDF corpora and compiles `deck_spec.json` files into both native editable Microsoft PowerPoint (`.pptx`) and Google Slides (`720 x 405 pt` REST `raw-batch` and CLI `batch` JSON).

Keep this skill isolated from any other presentation skills in your environment. Use only the scripts, schema, and references inside `.agents/skills/mcdecksey/`.

## Core Principles

1. **Recommend frameworks before building:** Analyze the user's data and notes against `references/diagram_decision_matrix.md`, propose the slide-by-slide outline, recommended archetypes/charts, alternatives, and color preset, and get user confirmation before compiling.
2. **On-demand custom diagrams:** If the user requests a diagram outside the 22 built-in archetypes (for example, Ansoff Matrix, Value Chain, or Kano Model), search the web, visually inspect a reference image, and recreate it natively using the active color tokens and 12-column grid.
3. **16:9 widescreen only:** Target `13.333" x 7.5"` (`960 x 540 pt`) in PowerPoint and `720 x 405 pt` (`0.75x` scale) in Google Slides.
4. **Adaptive color schemes:** Choose from 18 curated presets sourced from My Presentation Designer and Coolors Popular PowerPoint (plus `mckinsey_classic`), or adapt directly to user brand hex codes (`--primary-color`, `--accent-color`, `--secondary-color`, or `meta.colors`). Maintain high contrast and focal-vs-muted visual discipline.
5. **Bahasa Indonesia support:** Set `meta.language: "id"` or `--language id` for Indonesian decks. Localize prose, action titles (`<= 15` words, natural Indonesian business language), and source prefixes (`Sumber:`), while keeping framework names, diagram titles, and standard consulting terms in English (`EBITDA`, `CAGR`, `TAM/SAM/SOM`, `Porter's Five Forces`, `SWOT/TOWS`, `Business Model Canvas`, `MECE`, `Waterfall`, `Marimekko`, `Harvey Balls`, `KPI`, `ROI`, `Key Takeaways`).
6. **Key Takeaways per section/subsection:** Encourage adding a `key_takeaway` (or `key_takeaways`) callout strip at the end of each section or subsection and on dense exhibit slides so executives can scan the takeaway in seconds.
7. **Bottom section progress bar:** Populate `meta.sections` (or include `section_divider` slides) and tag slides with `section` so every content slide displays a bottom progress indicator showing the viewer's position in the deck.

## Workflow 1: Recommend and Build a Deck

1. **Inspect inputs and propose options:** Read the user's prompt, raw data, or notes. Consult `references/diagram_decision_matrix.md` and present:
   - Proposed slide outline and section list (`meta.sections`).
   - Recommended archetype or chart per slide plus 1 to 2 alternatives.
   - Recommended color preset (or user brand hex adaptation) and language (`en` or `id`).
   Wait for user confirmation (or adjustments) before generating the deck, unless the user explicitly tells you to build immediately.
2. **Handle custom diagram requests:** If the user requests a framework not in the 22 built-in archetypes, run the On-Demand Custom Diagram Protocol in `references/diagram_decision_matrix.md` before writing `deck_spec.json`.
3. **Author `deck_spec.json`:** Follow `references/deck_spec_reference.md` and `resources/slide_rules.md`:
   - Set `meta.palette` (or `meta.colors`), `meta.language` (`"en"` or `"id"`), and `meta.sections`.
   - Write complete action titles (`<= 15` words) stating the insight, not a topic label.
   - Add `key_takeaway` on section/subsection synthesis and dense analytical slides.
   - Include `source` and `footnote` on data slides (flag any math reconciliations or assumptions explicitly).
4. **Compile and validate:**
   ```powershell
   python .agents/skills/mcdecksey/scripts/build_deck.py `
     --spec <deck_spec.json> `
     --tokens .agents/skills/mcdecksey/resources/style_tokens.json `
     --out-pptx <output.pptx> `
     --out-gslides <gslides_rest.json> `
     --out-gslides-cli <gslides_cli.json> `
     --palette <preset_name> `
     --language en `
     --validate
   ```
5. **Upload to Google Slides (when requested):** Prefer `gslides mutate raw-batch <PRESENTATION_ID> -f <gslides_rest.json>` for exact native outlines and typography parity, or `gslides mutate batch <PRESENTATION_ID> -f <gslides_cli.json>`.
6. **Visual QA:** Export rendered slides (PowerPoint PNG or `gslides readonly export ... --format pdf`) and visually inspect them to confirm zero text clipping, clean contrast, and aligned borders.

## Workflow 2: Extract Design Tokens from a PDF Corpus

```powershell
python .agents/skills/mcdecksey/scripts/extract_tokens.py `
  --input <pdf_or_directory> `
  --output <extracted_tokens.json> `
  --max-pages-per-deck 25 `
  --schema .agents/skills/mcdecksey/resources/style_tokens.schema.json
```

Pass `--tokens <extracted_tokens.json>` to `build_deck.py` to adopt the extracted corporate identity.

## Available Assets

- **Data-to-Framework Matrix:** `references/diagram_decision_matrix.md`
- **Deck Spec Reference:** `references/deck_spec_reference.md`
- **Visual Rules & Archetype Guide:** `resources/slide_rules.md`
- **Validated Tokens & Schema:** `resources/style_tokens.json`, `resources/style_tokens.schema.json`
- **Showcase Spec (30 slides, all 22 archetypes + 9 charts):** `examples/showcase_deck_spec.json`
