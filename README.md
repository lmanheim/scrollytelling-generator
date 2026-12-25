# Scrollytelling generator

Turn a presentation deck (slide images, PDF, or PowerPoint) into a standalone, interactive scrollytelling webpage — using any AI coding agent that supports the open [Agent Skills](https://agentskills.io) standard.

**[View a live example →](https://lmanheim.github.io/talks/structure-first-design/)** *(a 25-slide conference talk transformed into a scrollytelling essay)*

![Finished scrollytelling output showing a slide with a dismissible frosted glass commentary overlay](assets/preview-output.png)

## Quick start (2 minutes)

### 1. Install the skill

```bash
# Shared Agent Skills path (Antigravity, Cursor, Codex, etc.)
git clone https://github.com/lmanheim/scrollytelling-generator.git \
  ~/.agents/skills/scrollytelling-generator

# Claude Code
git clone https://github.com/lmanheim/scrollytelling-generator.git \
  ~/.claude/skills/scrollytelling-generator
```

### 2. Run it on your slides

Put your slide images (exported from Keynote, PowerPoint, Google Slides, or Figma), a `.pdf` deck, or a `.pptx` file in a project folder, open your agent in that folder, and prompt:

> *"Use `scrollytelling-generator` to turn `my-talk.pdf` (or `./slides/`) into a scrollytelling webpage."*

No extra setup is needed if you start from exported slide images.

## How it works

The skill guides you through four short checkpoints so you stay in control of the story and visual style:

1. **Discover** — Reads your slides (and optional speaker notes), maps the narrative arc, and asks how you want the piece to sound.
2. **Explore** — Proposes 2–3 visual directions (dark or light themes, typography, palette) and builds a quick proof-of-concept page before committing to the full deck.
3. **Storyboard** — Generates an interactive `storyboard.html` you can open in your browser to review pacing, edit copy inline, and approve every beat.
4. **Build** — Assembles a single, zero-dependency `scrollytelling.html` file with accessible scroll motion, keyboard navigation, and reduced-motion support, then runs a final quality check.

![Interactive browser storyboard showing design tokens, pacing rhythm bar, and editable beat cards](assets/preview-storyboard.png)

## Supported inputs

| Source | Extra tools needed | Notes |
|---|---|---|
| **Folder of slide images** (`.png`, `.jpg`, `.webp`) | None *(Python 3 only)* | Fastest path — export images directly from Keynote, PowerPoint, Google Slides, or Figma. |
| **PDF deck** (`.pdf`) | `poppler` (`pdftoppm`, `pdftotext`) | Install via `brew install poppler` (macOS) or `sudo apt install poppler-utils` (Linux). |
| **PowerPoint deck** (`.pptx`) | LibreOffice + `poppler` + `python-pptx` | Run `./setup.sh` inside the skill folder to check/install `python-pptx` into a local venv. |

Optional speaker notes can be passed as a plain Markdown file (`--notes notes.md`) or read straight from `.pptx` notes.

---

<details>
<summary><strong>Manual CLI reference, tests &amp; project structure</strong></summary>

### Optional slide extraction (`scripts/extract.py`)

Run from your project directory (not inside the skill install directory):

```bash
# Image folder (Python stdlib only)
python3 <skill-dir>/scripts/extract.py ./exported-slides --notes notes.md --output-dir .

# PDF deck
python3 <skill-dir>/scripts/extract.py deck.pdf --format png --dpi 150 --output-dir .

# PPTX deck
<skill-dir>/scripts/.venv/bin/python3 <skill-dir>/scripts/extract.py deck.pptx --output-dir .
```

### Validation &amp; HTML build (`scripts/build.py`)

```bash
# Validate beat structure, slide files, alt text, and design tokens
python3 <skill-dir>/scripts/build.py storyboard.html --validate

# Build standalone HTML
python3 <skill-dir>/scripts/build.py storyboard.html --output scrollytelling.html

# Optional: build with a customized local copy of templates/base-scaffold.html
python3 <skill-dir>/scripts/build.py storyboard.html --scaffold custom-scaffold.html --output scrollytelling.html
```

### Script regression tests

Zero-dependency stdlib tests covering the deterministic Python scripts:

```bash
python3 -m unittest discover -s tests -v
```

### Project structure

```text
scrollytelling-generator/
├── SKILL.md                         # Skill workflow instructions
├── references/
│   ├── input-contract.md            # Slide & notes input format
│   ├── slides-data.schema.json      # Optional metadata schema
│   ├── discover-subagent-prompt.md  # Discover analysis prompt
│   ├── beat-types.md                # 11 layout beat types & anti-patterns
│   ├── storyboard-spec.md           # Storyboard data specifications
│   ├── build-guide.md               # Starter presets, tokens & CLI guide
│   └── quality-check.md             # Post-build QA checklist
├── templates/
│   ├── storyboard-scaffold.html     # Browser storyboard review & editing UI
│   └── base-scaffold.html           # Dark/light standalone HTML shell
├── scripts/
│   ├── extract.py                   # 3-mode slide extractor (images / PDF / PPTX)
│   └── build.py                     # Validator & standalone HTML builder
├── tests/
│   └── test_scripts.py              # Script contract & edge-case tests
├── assets/                          # README preview screenshots
├── setup.sh                         # Optional dependency checker/installer
└── LICENSE                          # MIT License
```

</details>

## License

MIT — Copyright (c) 2026 Lilach Manheim Laurio.
