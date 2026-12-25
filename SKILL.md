---
name: scrollytelling-generator
description: Convert presentation decks (slide images, PDFs, or PPTX) into editorial scrollytelling essays — standalone HTML or Astro pages — with intentional narrative pacing, visual beats, dark/light themes, and modern scroll motion. Use when turning a slide deck, conference talk, or Keynote/PowerPoint/Google Slides presentation into a scrollytelling webpage, interactive essay, or storyboard.
metadata:
  version: "2.0.0"
  author: "Lilach Manheim Laurio"
---

# Scrollytelling generator

Transform presentations into editorial scrollytelling reading experiences through four sequential phases: **Discover → Explore → Storyboard → Build**.

## Skill layout

All paths below are relative to `<skill-dir>` (this skill's install directory). Never edit files inside `<skill-dir>` — copy templates to the user's project directory before modifying.

```
<skill-dir>/
├── references/
│   ├── input-contract.md            # Slide input contract (images / PDF / PPTX / notes)
│   ├── slides-data.schema.json      # Optional slides-data.json JSON Schema
│   ├── discover-subagent-prompt.md  # Discover prompt (subagent or batched fallback)
│   ├── beat-types.md                # 11 canonical beat types + editorial anti-patterns
│   ├── storyboard-spec.md           # #beats-data + #design-system JSON specifications
│   ├── build-guide.md               # Themes, 4 aesthetic presets, build.py CLI & Astro mode
│   └── quality-check.md             # Post-build structural & editorial review checklist
├── templates/
│   ├── storyboard-scaffold.html     # Interactive browser storyboard editor
│   └── base-scaffold.html           # Dark/light standalone HTML/CSS/JS shell
├── scripts/                         # Run only — do not read into context
│   ├── extract.py                   # Optional 3-mode extractor (images / PDF / PPTX)
│   └── build.py                     # Deterministic HTML & Astro builder + validator
└── setup.sh                         # Optional dependency checker/installer
```

## Input contract (decoupled)

Minimum required input is a `slides/` folder of ordered slide images (`.png`, `.jpg`, `.jpeg`, `.webp`). Metadata (`slides-data.json` or a Markdown notes file) is optional — multimodal agents can inspect slide visuals directly.

Users and agents can bypass `scripts/extract.py` completely by exporting images from Keynote, PowerPoint, Google Slides, or Figma, or by using the host harness's built-in PPTX/PDF skill. See `references/input-contract.md` for details and `extract.py`'s three auto-detected modes (image folder with zero external deps, PDF with `pdftoppm`, PPTX with LibreOffice + `python-pptx`).

## Routing & state detection

Open with a brief, welcoming 2–3 line greeting naming the detected state and next step, and keep questions concise across all phases. Identify the presentation source and inspect the project directory to pick the next phase:

| State | Condition | Next phase |
|---|---|---|
| Fresh | No artifacts exist | Discover |
| Discovered | `discover-analysis.md` exists, no `explore-test.html` | Explore |
| Explored | `explore-test.html` exists, no `storyboard.html` | Storyboard |
| Storyboarded | `storyboard.html` exists, no output build | Build |
| Built | `scrollytelling.html` (or `.astro`) exists | Review / iterate |

If artifacts exist for a different source deck, treat as Fresh. Confirm the source and phase before proceeding.

## Core guidelines

- **Editorial first:** The goal is a presentation's narrative working as a *reading experience*, never a slide viewer. Treat `text-only`, `dramatic`, and `brief` beats as first-class narrative tissue.
- **Strong opinions, held loosely:** Explain editorial reasoning behind layout choices so the user can evaluate judgment, not just visuals. Keep rationales concise.
- **Context discipline:** Slide images dominate token cost. Isolate full-deck visual inspection in Discover; Explore reads 8–10 candidate slides; Storyboard reads 0–3 slides only to verify visual details.
- **Clear decision points:** Pause at each phase checkpoint with concise, structured choices so the user can steer voice, aesthetic polarity (dark or light), and beat pacing.
- **Deterministic assembly:** Run `scripts/build.py` rather than hand-writing final HTML. Do not read `extract.py` or `build.py` into context.

---

## Phase 1: Discover

**Goal:** Analyze the deck's narrative arc and write `discover-analysis.md` with a complete per-slide **Visual reference notes** table so downstream phases rarely re-read images.

1. **Isolate slide inspection (progressive optimization):**
   - *If your harness supports subagents:* Read `references/discover-subagent-prompt.md`, replace `{{SKILL_DIR}}`, `{{PROJECT_DIR}}`, and `{{SOURCE_PATH}}` (and optional `{{NOTES_PATH}}`), and delegate the full prompt to a subagent so all slide images stay out of the main context.
   - *If subagents are unavailable:* Follow `references/discover-subagent-prompt.md` directly in small batches of 5–8 slide images at a time, appending findings into `discover-analysis.md` until every slide is documented.
2. **Verify `discover-analysis.md`** exists and contains the full Visual reference notes table using canonical beat types.
3. **Summarize & align on voice:** Present an 8–10 line summary (thesis, section/slide counts, 2–3 key structural features). Propose 2–3 editorial voice options using real material from the deck, confirm audience and emphasis, and persist those choices as YAML frontmatter at the top of `discover-analysis.md`.
4. **Checkpoint:** Confirm summary and voice before entering Explore.

## Phase 2: Explore

**Goal:** Establish a distinct visual design system (dark or light) and map representative slides to beat types in `explore-test.html` using two light checkpoints so decisions stay focused.

1. **Read `discover-analysis.md`**, `references/beat-types.md`, and `references/build-guide.md`.
2. **Checkpoint A — Design system:** Ask whether the user has an existing design system to reuse. Otherwise, propose 2–3 genuinely distinct aesthetic directions — varying surface polarity (`dark` vs. `light`), typography pairings, accent palette, and `frameStyle` (`elevated`, `hairline`, or `flat`) from `references/build-guide.md`. Confirm direction before mapping slides.
3. **Selective visual mapping:** Read only the 8–10 candidate slide images flagged in `discover-analysis.md` and propose representative beat-type assignments with concise reasoning.
4. **Checkpoint B — Proof-of-concept:** Populate a mini storyboard (or temporary `#beats-data` + `#design-system` copy of `templates/storyboard-scaffold.html`) grouping representative beat types side-by-side, and compile it into `explore-test.html` via `python3 <skill-dir>/scripts/build.py <mini-storyboard>.html --output explore-test.html` (never hand-write the HTML shell). Iterate until the visual world and layout vocabulary feel right.

## Phase 3: Storyboard

**Goal:** Produce `storyboard.html` — the single source of truth containing both `<script type="application/json" id="design-system">` and `<script type="application/json" id="beats-data">`.

1. **Read references:** Re-read `references/storyboard-spec.md` and `references/beat-types.md`. Copy `<skill-dir>/templates/storyboard-scaffold.html` to the project directory as `storyboard.html`.
2. **Populate or iterate:**
   - *From scratch:* Write the confirmed `#design-system` JSON and full `#beats-data` JSON array (`status: "proposed"` for new beats, `"confirmed"` for approved beats) using the 11 canonical beat types: `text-only`, `dramatic`, `brief`, `slide`, `cinematic`, `slide-overlay`, `crossfade`, `triptych`, `split-side`, `stacked`, `break`.
   - *Iterating:* Apply copy, layout, ordering, or confirmation updates to `#beats-data` and `#design-system`.
   - *Reverse-engineering:* Extract beat sequence and design tokens from an existing HTML page with all statuses `"confirmed"`.
3. **Present briefly:** Share beat/section counts and offer to open `storyboard.html` in the browser (do not dump the entire beat list inline). Users can edit copy directly in the browser and save cleanly.
4. **Confirm beats:** Review section-by-section (or beat-by-beat / all-at-once if preferred) until all beats are `"confirmed"`. For decks exceeding ~35 beats, build section-by-section (`storyboard-s1.html`, etc.) and merge when ready.

## Phase 4: Build

**Goal:** Validate and assemble production standalone HTML (or an Astro page) from `storyboard.html`, then run an editorial QA pass.

1. **Read `references/build-guide.md`** and confirm all beats are `"confirmed"` and `#design-system` reflects the approved palette, typography, polarity (`dark`/`light`), and header settings.
2. **Validate first:**
   ```bash
   python3 <skill-dir>/scripts/build.py storyboard.html --validate
   ```
   Resolve any reported errors (missing slides, invalid types, broken JSON) before building.
3. **Build output:**
   - *Standalone HTML (default — reads `#design-system` directly from `storyboard.html`):*
     ```bash
     python3 <skill-dir>/scripts/build.py storyboard.html --output scrollytelling.html
     ```
     (Escape hatch: if structural HTML/CSS customization is needed beyond design tokens, copy `<skill-dir>/templates/base-scaffold.html` to the project directory and pass `--scaffold base-scaffold-custom.html`.)
   - *Astro page (optional):*
     ```bash
     python3 <skill-dir>/scripts/build.py storyboard.html --format astro --output talk.astro \
       --layout-import "../../layouts/ScrollytellingLayout.astro" \
       --slides-import "../../assets/slides/my-talk"
     ```
4. **Quality review:** Read `references/quality-check.md` and run every check against the built file. Present results in a brief status table plus two lists: **"Can fix now"** and **"Needs your input"**.
5. **Iterate & ship:** Fix copy or layout in `storyboard.html` (or design tokens in `#design-system`) and re-run `build.py`. Confirm the finished piece with the user.
