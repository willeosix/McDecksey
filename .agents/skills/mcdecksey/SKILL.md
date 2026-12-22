---
name: mcdecksey
description: Builds flexible 16:9 strategy-consulting and business-case-competition slide decks for Microsoft PowerPoint (.pptx) and Google Slides (720x405 pt REST raw-batch and CLI JSON), with pre-build framework recommendation, 18 curated color presets, Bahasa Indonesia support, Key Takeaways strips, and bottom section progress bars. Use when turning prompts, case prompts, notes, financial models, or research into executive presentations, case-competition pitches, custom-colored decks, charts, or business-analysis diagrams.
---

# McDecksey Slide System

McDecksey is a standalone skill for turning full research documents, academic papers, product briefs, and raw data across any major or domain into clean, editable 16:9 presentations for Microsoft PowerPoint (`.pptx`) and Google Slides (`720 x 405 pt` REST `raw-batch` and CLI `batch` JSON). It serves university students (research defenses, group assignments, app pitch decks, organization analyses) as well as corporate analysts, grounded in consulting-grade visual restraint.

Keep this skill isolated from any other presentation skills in your environment. Use only the scripts, schema, and references inside `.agents/skills/mcdecksey/`.

## Core Principles

1. **Interview and recommend before building:** Before writing `deck_spec.json`, interview the user with concise options (use case, audience/density, reference style profile, palette/audition, language, slide count) and propose a slide-by-slide framework plan with alternatives based on `references/diagram_decision_matrix.md`.
2. **Cross-domain research interpretation:** Digest full research papers, PDFs, or notes from any major (STEM/CS, Social Sciences, Policy, Economics, App/Product Pitch, Group Assignments, Organization Analysis) without forcing corporate jargon onto non-business topics.
3. **Layout variety and anti-slop discipline:** Vary slide layouts across consecutive slides (avoid repeating the same archetype 3+ times in a row). Prefer open whitespace, quiet `0.5pt` hairline dividers, and one bright focal exhibit per slide—avoid AI-template clutter (repetitive boxed cards, decorative rounded pill badges, emojis, or hype copy).
4. **On-demand custom diagrams:** If the user requests a diagram outside the 28 built-in archetypes (for example, Ansoff Matrix, Value Chain, Kano Model, or UML/System Flow), search the web, visually inspect a reference image, and recreate it natively using the active color tokens and 12-column grid.
5. **16:9 widescreen & extensible reference profiles:** Target `13.333" x 7.5"` (`960 x 540 pt`) in PowerPoint and `720 x 405 pt` (`0.75x` scale) in Google Slides. Load reference profiles from `resources/profiles/` (`mckinsey` default in V1; extensible for `bcg` and others via `--style-profile`).
6. **Adaptive color schemes:** Choose from 18 curated presets sourced from My Presentation Designer and Coolors Popular PowerPoint (plus `mckinsey_classic`), run `--audition` to preview 2–3 palettes side by side, or adapt directly to user brand hex codes (`--primary-color`, `--accent-color`, `--secondary-color`, or `meta.colors`).
7. **Bahasa Indonesia support:** Set `meta.language: "id"` or `--language id` for Indonesian decks. Localize prose, action titles (`<= 15` words, natural Indonesian), and source prefixes (`Sumber:`), while keeping framework names, diagram titles, and standard technical/consulting terms in English.
8. **Key Takeaways & bottom progress bar:** Encourage adding a `key_takeaway` callout strip at the end of each section/subsection and populate `meta.sections` so every content slide displays a bottom section progress bar.

## Workflow 1: Interview, Recommend, and Build a Deck

1. **Digest inputs & run the Pre-Build Interview:** Read the user's research document, prompt, or data. Unless the user explicitly instructed you to skip questions and build immediately, ask 4–5 concise questions (using `ask_question` or structured options) covering:
   - **Goal & use case:** Research defense, group assignment, application/startup pitch deck, organization analysis, or executive brief?
   - **Audience & density:** Live presentation (`speaker_led`, cleaner/larger type) or standalone submission/handout (`reading_first`, denser evidence)?
   - **Visual direction & reference profile:** Reference style profile (`mckinsey`, or custom/future `bcg`), surface (`crisp` vs. `warm_editorial`), and preferred palette (or offer a quick `--audition` visual sheet comparing 3 palettes)?
   - **Language & length:** English (`en`) or Bahasa Indonesia (`id`), plus target slide count?
2. **Propose slide-by-slide framework options:** Using `references/diagram_decision_matrix.md`, present a table listing each proposed slide, its recommended archetype/chart, 1–2 layout alternatives, and `meta.sections`. Ensure consecutive slides vary in layout so the deck never feels rigid. Wait for user confirmation before compiling.
2. **Handle custom diagram requests:** If the user requests a framework not in the 22 built-in archetypes, run the On-Demand Custom Diagram Protocol in `references/diagram_decision_matrix.md` before writing `deck_spec.json`.
3. **Author `deck_spec.json`:** Follow `references/deck_spec_reference.md` and `resources/slide_rules.md`:
   - Set `meta.palette` (or `meta.colors`), `meta.language` (`"en"` or `"id"`), and `meta.sections`.
   - Write complete action titles (`<= 15` words) stating the insight, not a topic label.
   - Add `key_takeaway` on section/subsection synthesis and dense analytical slides.
   - Include `source` and `footnote` on data slides (flag any math reconciliations or assumptions explicitly).
4. **Compile, validate, and visually QA:**
   ```powershell
   python .agents/skills/mcdecksey/scripts/build_deck.py `
     --spec <deck_spec.json> `
     --workspace <deck_workspace_dir> `
     --render-preview <deck_workspace_dir>/qa/preview `
     --palette <preset_name> `
     --density reading_first `
     --surface crisp `
     --language en `
     --delete-default-slide `
     --validate
   ```
   - Use `--audition <preset1> <preset2> <preset3>` when the user wants a side-by-side visual palette preview (`audition_sheet.png`) before building the full deck.
   - Use `"data_ref": {"file": "data.csv" | "model.xlsx", "sheet": "...", "range": "..."}` inside `chart_exhibit` or `comparison_table` to ingest tabular numbers directly without transcription errors.
   - Inspect `qa/preview/contact_sheet.png` and `qa/repair_packet.json` before delivery.
5. **Upload to Google Slides (when requested):** Prefer `gslides mutate raw-batch <PRESENTATION_ID> -f <gslides_rest.json>` (compiled with `--delete-default-slide`) for exact native outlines and typography parity, or `gslides mutate batch <PRESENTATION_ID> -f <gslides_cli.json>`.
6. **Audit or extract style from an existing `.pptx`:**
   ```powershell
   python .agents/skills/mcdecksey/scripts/inspect_deck.py audit --input <existing.pptx> --output audit.json
   python .agents/skills/mcdecksey/scripts/inspect_deck.py extract-style --input <template.pptx> --output extracted_tokens.json
   ```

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
