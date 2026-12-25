# Beat types reference

Editorial framework and 11 canonical layout patterns for converting presentations into scrollytelling essays. Implementations live in `templates/base-scaffold.html` and `scripts/build.py`.

## Design principles

Answer these four questions in Explore before picking colors, fonts, or beat types:

- **Purpose:** What is this piece trying to do? Inform, persuade, teach, or move?
- **Audience:** Who is reading this, and what do they already know?
- **Tone:** What voice fits the material? Editorial, analytical, conversational, cinematic, or technical?
- **Differentiation:** What makes this piece belong to *this* talk rather than a generic scrollytelling template?

### Aesthetic guidelines

- **Surface polarity (dark vs. light):** Match the canvas to the deck and tone — do not default to dark-and-gold. Dark stages frame luminous charts, cinema photography, and deep-colored slides. Light paper or Swiss off-white stages elevate analytical essays, editorial journalism, and light-canvas diagrams.
- **Typography:** Pair typefaces that serve the voice (editorial serif + readable serif, humanist sans + warm sans, geometric display + crisp mono). Keep display headlines wide enough to breathe (`820px` container, `text-wrap: balance`) and body prose constrained to a comfortable `66–68ch` reading measure.
- **Motion:** Motion should clarify structure, never decorate. Reveals settle calmly (`420–600ms` ease-out), crossfades track scroll 1:1 without lag, and every transition collapses gracefully under `prefers-reduced-motion: reduce`.
- **Spatial composition:** White space (or dark space) communicates priority. Give full narrative beats `100svh`, brief transitions `75svh`, and crossfades `200svh` of snappy scrub room. Never cover bright slides with dark radial vignettes.

---

## Canonical beat types (11)

### 1. `text-only`
**Function:** Carries the core narrative between visuals — synthesis, framing, reframing, and resolution.
**Layout:** Full-height centered display headline (`820px` max width, `text-wrap: balance`) with staggered body paragraphs (`66ch` measure). Supports optional closing CTA link and colophon.
**Use for:** Opening lede, synthesis after examples, narrative turns, and closing statements.

### 2. `dramatic`
**Function:** Maximum typographic weight for a single thesis, pivot, or emotional peak.
**Layout:** Large accent-tinted display line (`clamp(2.2rem, 5vw, 3.8rem)`), no body prose.
**Use for:** Central thesis, sharp one-line pivots, and bookend statements.

### 3. `brief`
**Function:** Spacious transitional pause (`75svh`) that resets pacing without the weight of a full text beat.
**Layout:** Single muted headline, no body text.
**Use for:** Rhetorical questions, section bridges, and setups before a visual payoff.

### 4. `slide`
**Function:** Lets a single slide command the stage without competing editorial prose.
**Layout:**
- **Beat 0 (Hero):** Frameless `100svh` stage on `--bg-hero` with `loading="eager" fetchpriority="high"`, scroll hint, and seamless gradient transition into the beat below.
- **Subsequent slides:** Crisp rounded 16:9 stage frame (elevation or hairline, zero dimming vignette) with an optional `68ch` left-aligned caption below.
**Use for:** Opening title slide, chapter openers, and self-explanatory visuals.

### 5. `cinematic`
**Function:** Full-bleed edge-to-edge visual immersion with subtle Ken Burns drift (disabled under reduced motion).
**Layout:** `100svh` full-bleed `object-fit: cover` frame with optional subtle bottom caption.
**Use for:** High-resolution photography, artwork, or atmospheric metaphors where the reader should *feel* before thinking.

### 6. `slide-overlay`
**Function:** Keeps a visual slide large and front-and-center while delivering punchy editorial commentary in a bottom-docked frosted glass band — readable immediately, dismissible on demand.
**Layout:** Crisp 16:9 stage frame with a full-width luminous off-white frosted glass band (`backdrop-filter: blur(24px) saturate(185%)` + specular top hairline and high-contrast dark ink) anchored at the bottom, visible by default, paired with an accessible `Hide commentary` / `Show commentary` toggle pill underneath. Automatically degrades statically below the slide on viewports `<= 700px`, `prefers-reduced-motion: reduce`, and no-JS, and switches to an opaque matching surface under `prefers-reduced-transparency: reduce`.
**Use for:** Annotated UI/dashboard critiques, dense screenshots where commentary should stay tightly coupled to the visual, or high-impact callout slides where the reader may also want to inspect the unobstructed image.

### 7. `crossfade`
**Function:** Scroll-scrubbed transformation between two closely aligned slides — shared context stays locked in place while structure, labels, or annotations change.
**Layout:** `200svh` sticky stage (`20%–80%` scrub band for responsive pacing with no dead zones) with clickable `Before` / `After` (or custom-labeled) segmented pills above a crisp 16:9 frame and a unified `68ch` left-aligned bottom caption rail. Captions cross-transition sequentially (Caption 1 exits completely before Caption 2 enters) so text never muddles mid-scroll. Collapses cleanly to click-to-toggle under reduced motion and stacks vertically without JS.
**Use for:** Before/after redesigns, grid overlays revealed on a layout, progressive chart builds, or general-to-specific framework comparisons.

### 8. `triptych`
**Function:** Displays three parallel examples side by side on a single screen with staggered reveal rhythm.
**Layout:** 3-column grid (single column on mobile), optional eyebrow label, framed thumbnails with pointer-gated hover lift, and per-panel descriptions + distinct alt text.
**Use for:** Three parallel patterns, workflow stages, or contrasting examples that gain meaning from simultaneous comparison.

### 9. `split-side`
**Function:** Places a framed slide and editorial narration side by side (`58% / 42%`, or `42% / 58%` with `reversed: true`).
**Layout:** Crisp 16:9 framed slide paired with eyebrow label, headline, and body paragraphs separated by a hairline vertical divider.
**Use for:** Diagrams, metaphors, or concept slides where the reader should glance back and forth between visual and prose.

### 10. `stacked`
**Function:** Full-width framed slide above (`900px` max width) paired with a centered `68ch` **left-aligned** editorial note rail below.
**Layout:** Maximizes diagram/chart legibility while keeping commentary directly underneath in natural reading alignment.
**Use for:** Wide dashboards, detailed before/after steps, or sequential builds where side-by-side layout would shrink the image too much.

### 11. `break`
**Function:** Quiet structural breath between major acts.
**Layout:** `30svh` centered roman numeral flanked by hairline rules (`role="separator"`).
**Use for:** Major section boundaries where a brief visual reset helps the narrative arc register.

---

## Anti-patterns

Avoid these patterns — they consistently degrade scrollytelling craft:

- **Slide viewer:** Wrapping original slides in prev/next arrows or carousel controls. Readers should experience a flowing essay, not click through a deck.
- **Every slide full-screen:** Using `slide` back-to-back without narrative texture. Mix text beats, `slide-overlay`, `crossfade`, `split-side`, and `stacked`.
- **No text interstitials:** Jumping directly from image to image. Text beats are where meaning lands; without them, the piece is just a gallery.
- **Vertical left accent border bars:** Putting a thick `border-left` accent stripe on callouts, quotes, stacked notes, or cards. It screams boilerplate blog/AI styling and clashes with editorial restraint — use typography, whitespace, and subtle hairline dividers instead.
- **Vignettes dimming bright slides:** Overlaying dark radial gradients on top of slide images washes out charts, dims white slide canvases, and harms legibility. Frame slides cleanly instead.
- **Presenter notes as UI:** Dumping raw speaker notes into a "Notes:" box or accordion. Rewrite spoken notes as crisp editorial prose.
- **Cookie-cutter pacing or uniform heights:** Forcing every beat into `100svh` or repeating the same beat type three+ times in a row. Let content density dictate height (`75svh` for `brief`, `30svh` for `break`, `200svh` for `crossfade`).
- **Generic AI aesthetics:** Defaulting to dark purple/neon gradients or unconsidered system fonts instead of choosing a purposeful dark or light visual world derived from the presentation's subject.
