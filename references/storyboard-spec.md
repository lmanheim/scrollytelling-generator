# Storyboard specification

`storyboard.html` is the **single source of truth** for the entire scrollytelling piece. It embeds two machine-readable JSON blocks consumed directly by `scripts/build.py`:

1. `<script type="application/json" id="design-system">` — theme polarity, typography, palette, frame style, and header settings.
2. `<script type="application/json" id="beats-data">` — the ordered `BEATS` array of layouts, slide references, editorial copy, and rationales.

---

## `#design-system` data structure

```json
{
  "title": "Structure-First Dashboard Design",
  "description": "An interactive scrollytelling walkthrough of using layout grids to design clear dashboards.",
  "aesthetic": "Deep plum stage with crisp geometric headings, rose accents, and calm eased motion.",
  "mode": "dark",
  "frameStyle": "elevated",
  "header": true,
  "brandTitle": "Structure-First Design",
  "backLabel": "Talks",
  "backHref": "/talks/",
  "slide_ext": "png",
  "fonts_link": "<link href=\"https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600&family=Source+Sans+3:wght@400;500&family=Inter:wght@500&display=swap\" rel=\"stylesheet\">",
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

| Field | Type | Default | Description |
|---|---|---|---|
| `title` | string | storyboard `<title>` | Document `<title>` and Beat 0 visually-hidden `<h1>` |
| `description` | string | generic essay description | `<meta name="description">` |
| `aesthetic` | string | omitted | Short aesthetic rationale rendered in `storyboard.html`'s design-system header |
| `mode` | `"dark"` \| `"light"` | `"dark"` | Sets `data-theme`, polarity-aware shadows, and frosted glass surface |
| `frameStyle` | `"elevated"` \| `"hairline"` \| `"flat"` | `"elevated"` | Controls slide stage shadows, hairlines, and frame radius |
| `header` | boolean \| object | `true` | Translucent fixed top bar with a top-left section label below the brand; set `false` for a minimal floating top-left section label |
| `brandTitle` | string | `title` | Left-aligned title inside the top header |
| `brandHref` | string | omitted | Optional link URL for `brandTitle` |
| `backLabel` / `backHref` | string | omitted | Optional right-aligned back link in the top header (e.g., `"Talks"` / `"/talks/"`) |
| `slide_ext` | string | auto-detected | Default slide image extension (`"png"`, `"jpg"`, `"webp"`) |
| `fonts_link` | string | scaffold default | Google Fonts `<link ...>` tag or stylesheet URL (`display=swap` added automatically) |
| `css_vars` | object | mode defaults | Semantic CSS custom property overrides (see `references/build-guide.md`) |

---

## `#beats-data` (`BEATS`) structure

Valid values for `type` (11 canonical types):
`text-only`, `dramatic`, `brief`, `slide`, `cinematic`, `slide-overlay`, `crossfade`, `triptych`, `split-side`, `stacked`, `break`.

| Field | Type | Required | Description |
|---|---|---|---|
| `section` | string | yes | Section label shown below the top bar (e.g., `"The problem"`, `"The grid"`) |
| `sn` | string | yes | Section number in roman numerals (e.g., `"i"`, `"ii"`, `"iii"`) |
| `type` | string | yes | One of the 11 canonical beat types above |
| `slides` | number[] | yes | 1-based slide numbers (`[]` for text/break, 1 for slide/overlay/split/stacked, 2 for crossfade, 3 for triptych) |
| `status` | string | yes | `"proposed"` or `"confirmed"` (all non-break beats should be `"confirmed"` before build) |
| `headline` | string | yes | Display headline (inline `<em>` allowed). Empty string if none |
| `body` | string | yes | Body prose (inline `<em>` allowed). `\n` separates paragraphs. Use `Caption 1:` / `Caption 2:` for `crossfade` and `Panel 1:` / `Panel 2:` / `Panel 3:` for `triptych` |
| `alt` | string \| string[] | yes | Accessible image description(s). Use `string` for single-slide beats, a 2-string array for `crossfade`, and a 3-string array for `triptych`. Empty string for text/break beats |
| `label` | string | no | Eyebrow label for `split-side`, `stacked`, `slide-overlay`, or `triptych` (e.g., `"Anti-pattern 2"`) |
| `labels` | string[] | no | For `crossfade` only: two segmented pill labels (e.g., `["12-column grid", "3 regions"]`). Defaults to `["Before", "After"]` |
| `reversed` | boolean | no | For `split-side` only: `true` puts text on the left and slide on the right |
| `ariaLabel` | string | no | Optional accessible `aria-label` override for visual sections |
| `cta` | `{label, href}` | no | Optional closing action button on the final text beat (e.g., `{"label": "Explore more talks", "href": "/talks/"}`) |
| `colophon` | string | no | Optional short provenance note rendered below the closing beat |
| `rationale` | string | yes | Concise editorial reasoning for this beat type. Empty string for `break` beats |

### Example beat objects

```json
[
  {
    "section": "Opening", "sn": "i", "type": "slide", "slides": [1], "status": "confirmed",
    "headline": "", "body": "",
    "alt": "Title slide: Designing dashboard layouts with a structure-first approach",
    "rationale": "Beat 0 frameless hero slide opens cleanly on --bg-hero with eager LCP loading and scroll hint."
  },
  {
    "section": "The problem", "sn": "ii", "type": "slide-overlay", "slides": [10], "status": "confirmed",
    "label": "Anti-pattern 2",
    "headline": "Four charts. Four equal boxes. <em>Zero hierarchy.</em>",
    "body": "The quadrant layout is the default because it requires no decisions. Equal space communicates equal importance — and when everything is equally important, nothing is.",
    "alt": "Dashboard with four equal-sized charts arranged in a 2x2 quadrant grid",
    "rationale": "Slide-overlay keeps the 2x2 dashboard large while docking frosted commentary at the bottom with a hide/show toggle."
  },
  {
    "section": "Grids in practice", "sn": "iii", "type": "crossfade", "slides": [16, 17], "status": "confirmed",
    "headline": "",
    "labels": ["12-column grid", "3 regions"],
    "body": "Caption 1: The homepage overlaid with its 12-column grid. Every story and rail snaps cleanly to the columns.\nCaption 2: Grouped into three regions, the grid organizes lead headlines and sidebars. The scaffolding disappears; the hierarchy remains.",
    "alt": [
      "Homepage overlaid with a 12-column layout grid",
      "Same homepage with shaded overlays grouping columns into three editorial regions"
    ],
    "rationale": "Crossfade locks the shared page in place while scroll or pills reveal how columns collapse into three regions."
  },
  {
    "section": "The grid", "sn": "iii", "type": "triptych", "slides": [13, 14, 15], "status": "confirmed",
    "headline": "",
    "body": "Panel 1: <em>The basic grid</em> — equal rows and columns. A starting point, but no real structure yet.\nPanel 2: <em>The column grid</em> — columns with gutters to group content into regions.\nPanel 3: <em>The modular grid</em> — intersecting columns and rows that build flexible modules.",
    "alt": [
      "Diagram of a basic uniform grid",
      "Diagram of a column grid with vertical gutters",
      "Diagram of a modular grid with columns and rows"
    ],
    "rationale": "Triptych compares three progressive grid types side by side with staggered reveal."
  },
  {
    "section": "The transformation", "sn": "iv", "type": "stacked", "slides": [25], "status": "confirmed",
    "label": "After",
    "headline": "Second pass: design with a grid",
    "body": "A three-column layout with a KPI banner at top, sparklines in a row, and detailed tables below. Every element has a deliberate size and position.\nThis is what happens when layout becomes a design decision instead of an afterthought.",
    "alt": "Redesigned three-column dashboard with KPI banner, three sparklines, and two data tables",
    "rationale": "Stacked gives the full redesigned dashboard maximum width above a 68ch left-aligned prose rail."
  },
  {
    "section": "Close", "sn": "v", "type": "text-only", "slides": [], "status": "confirmed",
    "headline": "Structure first. Everything else follows.",
    "body": "Start with a grid. Decide what matters most and give it the space it deserves.",
    "alt": "",
    "cta": { "label": "Explore more talks", "href": "/talks/" },
    "colophon": "Adapted from presentation slides into an interactive scrollytelling essay.",
    "rationale": "Closing synthesis resolves the thesis with an optional CTA and colophon."
  }
]
```

## Section-by-section & reverse-engineering workflows

- **Incremental storyboards:** For decks exceeding ~35 beats, split into `storyboard-s1.html`, `storyboard-s2.html`, etc., then combine into one `storyboard.html` before the final build.
- **Reverse-engineering from HTML:** Read existing beat sections by class name, reconstruct `#beats-data` with `"status": "confirmed"` and `#design-system` from `:root` tokens, and save into `storyboard.html`.
