# Input contract

`scrollytelling-generator` is decoupled from any specific presentation format or office suite. Every downstream phase (Discover, Explore, Storyboard, Build) consumes a simple, portable directory layout.

## Minimum required input

```
project-dir/
└── slides/
    ├── slide-001.png   (or .jpg / .jpeg / .webp)
    ├── slide-002.png
    └── ...
```

That's it. If you already have exported slide images, you can skip `scripts/extract.py` entirely — a multimodal agent can inspect the slide visuals directly during Discover.

## Optional metadata

| Artifact | Required? | Purpose |
|---|---|---|
| `slides/` | **Yes** | Ordered slide images (`.png`, `.jpg`, `.jpeg`, `.webp`). Zero-padded names (`slide-001.png`) are recommended. |
| `slides-data.json` | Optional | Structured slide text, titles, speaker notes, and layout hints. See `references/slides-data.schema.json`. Only `number` and `image` are required per slide. |
| Plain Markdown notes (`notes.md`) | Optional | Presenter notes or script. Can be passed to `extract.py --notes notes.md` or read directly during Discover. |

## Bypassing `extract.py`

You never have to install LibreOffice or `python-pptx` if you prepare `slides/` another way:

- **Keynote:** File → Export To → Images (PNG or JPEG) → save into `slides/`.
- **PowerPoint:** File → Export → PNG/JPEG (Save Every Slide) → save into `slides/`.
- **Google Slides:** File → Download → PDF Document (`.pdf`), then run `extract.py deck.pdf` (requires only `poppler`), or export individual PNGs.
- **Figma / Pitch / Canva:** Export frames as PNGs into `slides/`.
- **Host harness PPTX/PDF skill:** If your coding agent already has a built-in PPTX or PDF tool/skill, let it export slide images into `slides/` and write `slides-data.json` matching `references/slides-data.schema.json`.

## Using optional `scripts/extract.py`

`scripts/extract.py` auto-detects three input modes from the path you pass:

### 1. Image folder (zero external dependencies — Python stdlib only)

```bash
python3 <skill-dir>/scripts/extract.py path/to/exported-slides/ --output-dir .
python3 <skill-dir>/scripts/extract.py path/to/exported-slides/ --notes speaker-notes.md --output-dir .
```

Scans `.png`, `.jpg`, `.jpeg`, and `.webp` files in natural sort order (`slide-2.png` before `slide-10.png`). If the source folder is outside `<output-dir>/slides/`, copies images into `slides/slide-NNN.<ext>`. If the source folder *is* `<output-dir>/slides/`, indexes files in place without duplicating them.

### 2. PDF deck (requires only `pdftoppm` from `poppler`)

```bash
python3 <skill-dir>/scripts/extract.py deck.pdf --output-dir . --format png --dpi 150
python3 <skill-dir>/scripts/extract.py deck.pdf --notes speaker-notes.md --output-dir .
```

Renders PDF pages to `slides/slide-NNN.png` (or `.jpg`). If `pdftotext` (also bundled with `poppler`) is available, extracts per-page text into `title` and `text_content` in `slides-data.json`.

### 3. PPTX deck (requires LibreOffice + `python-pptx` + `pdftoppm`)

```bash
<skill-dir>/scripts/.venv/bin/python3 <skill-dir>/scripts/extract.py deck.pptx --output-dir . --format png --dpi 150
```

Exports slide images via LibreOffice → PDF → `pdftoppm` and extracts slide titles, body text, speaker notes, and layout names via `python-pptx`.

## Markdown notes format (`--notes`)

When passing `--notes notes.md`, `extract.py` parses speaker notes in either of two formats:

1. **Numbered slide headings** (recommended — allows skipping slides without notes):
   ```markdown
   ## Slide 1: Opening title
   Welcome everyone. Today we're talking about layout structure.

   ## Slide 4
   Notice how all four quadrants compete equally for attention.
   ```
2. **Horizontal-rule dividers** (if no `Slide N` headings exist):
   Blocks separated by `---` are mapped sequentially to slides 1, 2, 3, ...
