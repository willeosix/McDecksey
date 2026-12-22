# Reference Style Profiles

This directory holds modular consulting/design reference profiles so McDecksey can support multiple visual systems (for example, `mckinsey` in V1 and `bcg` in V1.1+) without rewriting the compiler.

## Adding a new reference profile (e.g., `bcg`)

1. Run `scripts/extract_tokens.py --input <bcg_pdfs_dir> --output .agents/skills/mcdecksey/resources/profiles/bcg_tokens.json` (or `inspect_deck.py extract-style` on `.pptx` templates).
2. Add `bcg.json` in this folder pointing `tokens_file` to `bcg_tokens.json` and specifying `default_palette`, `default_surface`, `default_density`, and `layout_guidance`.
3. Invoke with `python .agents/skills/mcdecksey/scripts/build_deck.py --spec <deck.json> --style-profile bcg ...`.
