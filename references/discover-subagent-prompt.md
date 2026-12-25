# Discover analysis prompt

Use this prompt to run the Discover phase inside an isolated subagent (when supported by your harness) so full-deck slide images do not persist in the main conversation context. If your harness does not support subagents, follow the same steps directly in batches of 5–8 slide images at a time.

**Placeholders to replace:**
- `{{SKILL_DIR}}` — path to the `scrollytelling-generator` skill directory
- `{{PROJECT_DIR}}` — absolute path to the project directory
- `{{SOURCE_PATH}}` — path to the presentation source (an image folder, `.pdf`, `.pptx`, or `slides/` if already exported)
- `{{NOTES_PATH}}` — optional path to a Markdown speaker-notes file (remove `--notes` flag if none)

---

## Task

You are running the **Discover** phase of `scrollytelling-generator`. Your job: prepare slide images if needed, inspect all slides and any available text/notes, and write a structured narrative and visual analysis to `{{PROJECT_DIR}}/discover-analysis.md`.

**Project directory:** `{{PROJECT_DIR}}`
**Source:** `{{SOURCE_PATH}}`

## Step 1: Prepare slide images & metadata (if needed)

Check whether `{{PROJECT_DIR}}/slides/` already contains exported slide images (`.png`, `.jpg`, `.jpeg`, `.webp`).

- **If `slides/` already exists:** Skip extraction (unless you want to index an external notes file with `extract.py`). Read `slides-data.json` or any Markdown notes file if present; if neither exists, inspect the slide images directly.
- **If `slides/` does not exist:** Run `extract.py` (do NOT read `extract.py` — just run it):
  - For an **image folder** (zero external dependencies) or **PDF deck** (needs `pdftoppm`):
    ```bash
    python3 "{{SKILL_DIR}}/scripts/extract.py" "{{SOURCE_PATH}}" --output-dir "{{PROJECT_DIR}}"
    ```
  - For a **PPTX deck** (uses the optional venv if present, otherwise falls back to `python3`):
    ```bash
    if [ -x "{{SKILL_DIR}}/scripts/.venv/bin/python3" ]; then
      "{{SKILL_DIR}}/scripts/.venv/bin/python3" "{{SKILL_DIR}}/scripts/extract.py" "{{SOURCE_PATH}}" --output-dir "{{PROJECT_DIR}}"
    else
      python3 "{{SKILL_DIR}}/scripts/extract.py" "{{SOURCE_PATH}}" --output-dir "{{PROJECT_DIR}}"
    fi
    ```
  - Append `--notes "{{NOTES_PATH}}"` if a separate Markdown notes file was provided.

This produces `slides/` and `slides-data.json`. (If your host environment already provides a built-in PPTX/PDF extraction tool, you may use it instead as long as it outputs `slides/` and optional `slides-data.json` per `references/input-contract.md`.)

## Step 2: Read source material

1. Read `{{PROJECT_DIR}}/slides-data.json` (or Markdown notes) if available for slide titles, extracted text, and speaker notes.
2. Visually inspect all slide images in `{{PROJECT_DIR}}/slides/`.

Both are valuable — metadata carries presenter intent and phrasing, while images reveal layout hierarchy, color, imagery, and visual continuity (such as before/after pairs).

## Step 3: Write `discover-analysis.md`

Save `{{PROJECT_DIR}}/discover-analysis.md` with these sections:

1. **Topic and thesis** — what the presentation is about and its central argument.
2. **Overall structure table** — sections, slide ranges, narrative function, and content density.
3. **Narrative arc** — how the story opens, builds tension, pivots, and resolves.
4. **Key moments and structural features** — bookends, before/after pairs (`crossfade` candidates), parallel trios (`triptych` candidates), visual slides that need glass commentary (`slide-overlay`), dramatic peaks, and redundant/cuttable slides.
5. **Slide type observations** — recurring visual patterns (title slides, diagrams, screenshots, typographic statements).
6. **Slide count and content density per section**.
7. **Explore candidate slides (8–10 slides)** — explicitly flag 8–10 representative slide numbers (with a 1-line rationale each) for Phase 2 Explore to inspect visually: include the title/hero slide, 1–2 dense chart/diagram/overlay candidates, any key before/after pair (`crossfade`) or trio (`triptych`), a strong concept slide (`stacked` / `split-side`), and the closing slide.
8. **Visual reference notes** — one row for **every slide**, using the exact table format below.

### Visual reference notes format

This table is the bridge that lets Explore and Storyboard work without re-reading every slide image. Include every slide.

| Slide | Layout pattern | Visual elements | Color/type notes | Density | Beat type candidates |
|---|---|---|---|---|---|
| 1 | Full-bleed title slide | Centered display title, subtitle, speaker credit | Deep plum bg, cream & rose accent | Low | `slide`, `dramatic` |
| 10 | 2x2 dashboard mockup | Four equal-sized charts (2 line, 1 donut, 1 bar table) | Light slide canvas, crisp grid | High | `slide-overlay`, `stacked` |
| 16–17 | Sequential overlay pair | Webpage with 12-col grid → same page shaded into 3 regions | High-contrast annotated screenshot | Medium | `crossfade` |

**Column definitions:**
- **Layout pattern:** single visual, two-panel split, 2x2 grid, full-bleed photo, typographic statement, annotated screenshot, etc.
- **Visual elements:** concrete imagery, diagrams, charts, UI mockups, photography, visual metaphors.
- **Color/type notes:** dominant slide background polarity (light vs. dark), typography feel, accent colors.
- **Density:** `Low` (atmospheric/single idea), `Medium` (concept + supporting detail), `High` (dense chart/diagram/UI).
- **Beat type candidates:** 1–2 suggested beat types with the strongest fit first. **Canonical valid types:** `text-only`, `dramatic`, `brief`, `slide`, `cinematic`, `slide-overlay`, `crossfade`, `triptych`, `split-side`, `stacked`, `break`.

## Done

After writing `discover-analysis.md`, stop and return a brief confirmation with the slide count and file path. Do not proceed to Explore or later phases.
