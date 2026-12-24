# Scrollytelling generator

An open [Agent Skill](https://agentskills.io) that transforms presentation decks into editorial scrollytelling essays — standalone HTML or Astro pages — with intentional narrative pacing, dark or light visual design systems, frosted glass overlays, pill-synced scroll crossfades, and accessible modern motion.

> **Live Demo:** [Designing dashboard layouts with a structure-first approach](https://lmanheim.github.io/talks/structure-first-design/) — a 25-slide conference talk transformed into an editorial scrollytelling essay.

## Why this exists

Slide decks trap narrative in presenter notes and linear clicks. `scrollytelling-generator` pairs LLM editorial judgment with a deterministic Python builder so your talk becomes a crafted reading experience rather than a slide viewer:

- **Decoupled input contract:** Start from a plain folder of exported slide images (`.png`, `.jpg`, `.webp` — zero dependencies!), a `.pdf` deck (needs only `poppler`), a `.pptx` deck, or your agent's own built-in PPTX/PDF skill. No LibreOffice required unless converting `.pptx` directly.
- **Dark & light visual flexibility:** Full semantic CSS tokens (`mode: "dark" | "light"`, `frameStyle: "elevated" | "hairline" | "flat"`, `color-mix()` frosted glass and hairlines, zero hardcoded palette leaks) with four starter aesthetic presets across dark cinema, deep plum, warm paper, and Swiss minimal.
- **11 canonical beat types:** `text-only`, `dramatic`, `brief`, `slide`, `cinematic`, `slide-overlay` (bottom-docked frosted glass commentary with accessible hide/show toggle), `crossfade` (scroll-scrubbed comparison with clickable Before/After pills and sequential captions), `triptych`, `split-side`, `stacked`, and `break`.
- **Single-source-of-truth storyboard:** `storyboard.html` embeds both `#design-system` and `#beats-data` JSON, renders a visual pacing rhythm strip + design-system swatches in the browser, supports inline editing with clean File System Access saving, and feeds `scripts/build.py` directly.
- **Standalone HTML or Astro output:** Emit a zero-dependency single HTML file by default, or pass `--format astro` to generate a clean Astro page with `<Picture />` AVIF/WebP imports.

## The four phases

1. **Discover** — Inspects slide visuals and optional notes (isolated in a subagent when supported) and writes `discover-analysis.md` with a per-slide visual reference table.
2. **Explore** — Establishes the visual design system (surface polarity, typography, palette) first, then maps representative slides to beat types in `explore-test.html`.
3. **Storyboard** — Builds `storyboard.html` with `#design-system` + `#beats-data` JSON, pacing rhythm strip, and concise editorial rationales you can edit in the browser.
4. **Build** — Validates with `scripts/build.py --validate`, assembles standalone HTML or an Astro page, and runs an editorial + accessibility quality check.

## Installation

Works with any coding agent that supports the Agent Skills standard (Antigravity, Cursor, Codex, Claude Code, etc.).

```bash
# Antigravity / Cursor / Codex (shared open skills path)
git clone https://github.com/lmanheim/scrollytelling-generator.git \
  ~/.agents/skills/scrollytelling-generator

# Claude Code
git clone https://github.com/lmanheim/scrollytelling-generator.git \
  ~/.claude/skills/scrollytelling-generator

# Optional: check dependencies / install python-pptx venv (only needed for direct .pptx extraction)
cd <skill-dir> && ./setup.sh
```

Invoke the skill in your agent (for example `/scrollytelling-generator` or by asking your agent to turn a slide folder, PDF, or PPTX into a scrollytelling essay).

## Input & CLI quick reference

### Optional extraction (`scripts/extract.py`)

You can skip `extract.py` completely by exporting slide PNGs/JPGs from Keynote, PowerPoint, Google Slides, or Figma into `slides/`. Or let `extract.py` auto-detect your source:

```bash
# 1. Image folder (Python stdlib only — zero external dependencies)
python3 scripts/extract.py path/to/slides/ --notes speaker-notes.md --output-dir .

# 2. PDF deck (requires only poppler: pdftoppm / pdftotext)
python3 scripts/extract.py deck.pdf --format png --dpi 150 --output-dir .

# 3. PPTX deck (requires LibreOffice + python-pptx + poppler)
scripts/.venv/bin/python3 scripts/extract.py deck.pptx --format png --dpi 150 --output-dir .
```

### Validation & building (`scripts/build.py`)

```bash
# Validate beat types, slide files, alt text, and design-system JSON
python3 scripts/build.py storyboard.html --validate

# Build standalone HTML (default — reads #design-system directly from storyboard.html)
python3 scripts/build.py storyboard.html --output scrollytelling.html

# Build an Astro page targeting ScrollytellingLayout
python3 scripts/build.py storyboard.html --format astro --output talk.astro \
  --title "Structure-First Dashboard Design" \
  --layout-import "../../layouts/ScrollytellingLayout.astro" \
  --slides-import "../../assets/slides/my-talk"
```

## Requirements

- **Required:** Python 3.8+ (sufficient for image-folder indexing, validation, and standalone HTML / Astro builds — zero third-party Python packages needed).
- **Optional (PDF decks & multi-slide PPTX export):** `poppler` (`pdftoppm` + `pdftotext`)
  ```bash
  brew install poppler          # macOS
  sudo apt install poppler-utils # Linux
  ```
- **Optional (direct `.pptx` conversion only):** LibreOffice + `python-pptx` (installed into `scripts/.venv/` by `./setup.sh`)
  ```bash
  brew install --cask libreoffice # macOS
  sudo apt install libreoffice    # Linux
  ```

## Project structure

```
scrollytelling-generator/
├── references/
│   ├── input-contract.md            # Decoupled slide I/O contract
│   ├── slides-data.schema.json      # Optional slides-data.json schema
│   ├── discover-subagent-prompt.md  # Discover analysis prompt
│   ├── beat-types.md                # 11 canonical beat types + anti-patterns
│   ├── storyboard-spec.md           # #design-system & #beats-data specs
│   ├── build-guide.md               # Dark/light presets, tokens & CLI guide
│   └── quality-check.md             # Post-build structural & editorial QA
├── templates/
│   ├── storyboard-scaffold.html     # Interactive browser storyboard editor
│   └── base-scaffold.html           # Dark/light standalone HTML/CSS/JS shell
├── scripts/
│   ├── extract.py                   # 3-mode slide extractor (images/PDF/PPTX)
│   └── build.py                     # HTML & Astro builder + validator
├── setup.sh                         # Optional dependency checker/installer
├── SKILL.md                         # Harness-agnostic skill instructions
├── LICENSE                          # MIT License
└── README.md
```

## License

MIT — Copyright (c) 2026 Lilach Manheim Laurio.
