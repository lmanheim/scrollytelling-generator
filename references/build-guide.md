# Build guide

Reference for customizing visual design systems and running `scripts/build.py`. Do not read `scripts/build.py` into context — run it via CLI.

## Single source of truth: `#design-system`

`scripts/build.py` reads `<script type="application/json" id="design-system">` directly from `storyboard.html` and injects typography, surface polarity (`dark` or `light`), semantic color tokens, `frameStyle`, and header settings into `templates/base-scaffold.html`.

All frosted glass bands, translucent header backdrops, hairlines, and elevation shadows derive automatically from semantic tokens via `color-mix(in srgb, ...)` — never hardcode `rgba(...)` palette values.

### Semantic CSS tokens

| Token | Role |
|---|---|
| `--bg` | Primary page canvas |
| `--bg-hero` | Opening hero backdrop (transitions smoothly into `--bg`) and translucent top-bar backdrop |
| `--surface` | Elevated surface and light-mode overlay glass base |
| `--text` / `--text-dim` / `--text-faint` | Primary, secondary, and muted ink (`--text-faint` must maintain >= 4.5:1 WCAG AA contrast) |
| `--accent` / `--accent-light` | Primary accent and emphasis tint |
| `--accent-ink` | High-contrast ink rendered *on top* of `--accent` fills (active pills, CTA hover, skip link) |
| `--overlay-accent` | Optional dark-ink accent override for frosted `slide-overlay` labels and emphasis (auto-derived from `--accent` by default) |
| `--border` / `--shadow-color` | Hairline border and shadow base color |
| `--font-display` / `--font-heading` / `--font-body` / `--font-eyebrow` | Typography roles |
| `--font-display-weight` / `--font-heading-weight` | Display and section-heading weights (set `400` for single-weight serifs like `Instrument Serif` to avoid faux-bolding, `500`–`600` for geometric sans) |
| `--em-style` | Emphasis `<em>` font style (`italic` for editorial serifs, `normal` for color-tinted sans accents) |
| `--radius-frame` | Slide stage corner radius (default `8px`, `0px` under `frameStyle: "flat"`) |

---

## Starter aesthetic presets

Use these during Explore to propose genuinely distinct visual worlds — mix dark and light options rather than defaulting to one palette.

### 1. Dark Cinema Stage (`mode: "dark"`, `frameStyle: "elevated"`)
Warm obsidian theater with muted brass accents and literary serifs — ideal for storytelling, design history, and photography-rich decks.

```json
{
  "mode": "dark",
  "frameStyle": "elevated",
  "fonts_link": "https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Literata:ital,opsz,wght@0,7..72,400;0,7..72,500;1,7..72,400&family=DM+Mono:wght@400;500&display=swap",
  "css_vars": {
    "--bg": "#12101a",
    "--bg-hero": "#0a0810",
    "--surface": "#1a1724",
    "--text": "#f0ede6",
    "--text-dim": "#b8b1a6",
    "--text-faint": "#9a9390",
    "--accent": "#d4a359",
    "--accent-light": "#e8c688",
    "--accent-ink": "#0a0810",
    "--font-display": "'Instrument Serif', Georgia, serif",
    "--font-heading": "'Instrument Serif', Georgia, serif",
    "--font-body": "'Literata', Georgia, serif",
    "--font-eyebrow": "'DM Mono', monospace",
    "--font-display-weight": "400",
    "--font-heading-weight": "400",
    "--em-style": "italic"
  }
}
```

### 2. Deep Plum / Slate Stage (`mode: "dark"`, `frameStyle: "elevated"`)
Contemporary conference-talk stage with crisp geometric headings and warm rose accents — frames bright UI and dashboard slides cleanly.

```json
{
  "mode": "dark",
  "frameStyle": "elevated",
  "fonts_link": "https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600&family=Source+Sans+3:wght@400;500&family=Inter:wght@500&display=swap",
  "css_vars": {
    "--bg": "#1e1a2e",
    "--bg-hero": "#13071d",
    "--surface": "#27213b",
    "--text": "#f0ede6",
    "--text-dim": "#b8b1a6",
    "--text-faint": "#9a9390",
    "--accent": "#e8a0bf",
    "--accent-light": "#f0bdd4",
    "--accent-ink": "#13071d",
    "--font-display": "'Plus Jakarta Sans', sans-serif",
    "--font-heading": "'Plus Jakarta Sans', sans-serif",
    "--font-body": "'Source Sans 3', sans-serif",
    "--font-eyebrow": "'Inter', sans-serif",
    "--font-display-weight": "600",
    "--font-heading-weight": "600",
    "--em-style": "normal"
  }
}
```

### 3. Warm Editorial Paper (`mode: "light"`, `frameStyle: "elevated"`)
Sunlit magazine essay aesthetic on warm rag paper with terracotta ink — ideal for essays, research narratives, and light-canvas decks.

```json
{
  "mode": "light",
  "frameStyle": "elevated",
  "fonts_link": "https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,500;0,6..72,600;1,6..72,500&family=Source+Serif+4:ital,opsz,wght@0,8..60,400;0,8..60,500;1,8..60,400&family=IBM+Plex+Mono:wght@400;500&display=swap",
  "css_vars": {
    "--bg": "#f6f3ec",
    "--bg-hero": "#ebe5d8",
    "--surface": "#fffdf9",
    "--text": "#1d1a16",
    "--text-dim": "#4d463e",
    "--text-faint": "#665e54",
    "--accent": "#9e4324",
    "--accent-light": "#7e3218",
    "--accent-ink": "#fffdf9",
    "--font-display": "'Newsreader', Georgia, serif",
    "--font-heading": "'Newsreader', Georgia, serif",
    "--font-body": "'Source Serif 4', Georgia, serif",
    "--font-eyebrow": "'IBM Plex Mono', monospace",
    "--font-display-weight": "500",
    "--font-heading-weight": "600",
    "--em-style": "italic"
  }
}
```

### 4. Swiss Minimal (`mode: "light"`, `frameStyle: "hairline"`)
Gallery-clean off-white grid with cobalt ink and hairline slide frames — ideal for product engineering, data architecture, and systems talks.

```json
{
  "mode": "light",
  "frameStyle": "hairline",
  "fonts_link": "https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600&family=IBM+Plex+Sans:wght@400;500&family=IBM+Plex+Mono:wght@400;500&display=swap",
  "css_vars": {
    "--bg": "#f8f9fa",
    "--bg-hero": "#eef1f4",
    "--surface": "#ffffff",
    "--text": "#111318",
    "--text-dim": "#434954",
    "--text-faint": "#5c6472",
    "--accent": "#1d4ed8",
    "--accent-light": "#1e40af",
    "--accent-ink": "#ffffff",
    "--radius-frame": "4px",
    "--font-display": "'Space Grotesk', sans-serif",
    "--font-heading": "'Space Grotesk', sans-serif",
    "--font-body": "'IBM Plex Sans', sans-serif",
    "--font-eyebrow": "'IBM Plex Mono', monospace",
    "--font-display-weight": "600",
    "--font-heading-weight": "600",
    "--em-style": "normal"
  }
}
```

---

## CLI usage (`scripts/build.py`)

### 1. Validate storyboard structure & image paths

```bash
python3 <skill-dir>/scripts/build.py storyboard.html --validate
```

Checks all 11 beat types, slide counts, slide files on disk (auto-detecting `.png`/`.jpg`/`.jpeg`/`.webp` or reading `slides-data.json`), alt text arrays, `#design-system` validity, consecutive beat-type runs, and unconfirmed beats.

### 2. Build standalone HTML (default)

```bash
python3 <skill-dir>/scripts/build.py storyboard.html --output scrollytelling.html
```

Produces one self-contained HTML file with zero runtime dependencies, referencing relative `slides/` images.

**Custom scaffold escape hatch:** If a project needs custom HTML structure or CSS rules beyond `#design-system` tokens, copy `<skill-dir>/templates/base-scaffold.html` into the project directory, edit the copy, and pass `--scaffold`:

```bash
python3 <skill-dir>/scripts/build.py storyboard.html --output scrollytelling.html --scaffold base-scaffold-custom.html
```

### 3. Build an Astro page (`--format astro`)

Generates a clean `.astro` page importing `{ Picture } from 'astro:assets'`, `ScrollytellingLayout`, and unique sorted `slideNNN` image assets:

```bash
python3 <skill-dir>/scripts/build.py storyboard.html \
  --format astro \
  --output src/pages/talks/my-talk.astro \
  --title "My Talk Title" \
  --description "One-sentence summary for meta tags." \
  --layout-import "../../layouts/ScrollytellingLayout.astro" \
  --slides-import "../../assets/slides/my-talk" \
  --slide-ext png
```

Optional overrides (`--title`, `--description`, `--slide-ext`) work in both `html` and `astro` modes.
