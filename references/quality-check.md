# Quality check protocol

Run this checklist after building output with `scripts/build.py`. Present results as a brief category table plus two actionable lists: **"Can fix now"** and **"Needs your input"**. Always display results even when every check passes.

## 1. Visual hierarchy & polarity

- [ ] Surface polarity (`dark` or `light`) harmonizes with the slides; no muddy contrast or clashing borders
- [ ] `--text-faint` and frosted `slide-overlay` captions remain legible (WCAG AA >= 4.5:1) over bright and dark slides alike
- [ ] Display headings (`820px` balanced container) and body prose (`66–68ch` rail) have crisp visual hierarchy
- [ ] Emphasis (`<em>`) is used sparingly for genuine tonal stress, not sprinkled on every sentence
- [ ] Zero vertical left accent border bars on prose, callouts, or stacked notes; zero dark vignettes dimming slides

## 2. Pacing & beat craft

- [ ] Text beats provide narrative breathing room between visual sequences
- [ ] `brief` beats (`75svh`) carry a single transitional thought with no body paragraphs
- [ ] `slide-overlay` commentary is concise enough to stay clear of the slide's focal point and toggles cleanly
- [ ] `crossfade` pill labels (`labels`) are concise and domain-specific (not generic if clearer labels apply), and Captions 1 & 2 describe meaningful change
- [ ] Section breaks clearly mark structural shifts without feeling repetitive

## 3. Technical & accessibility

`build.py --validate` handles structural schema checks and file paths. Verify in the built output:

- [ ] No unreplaced placeholders (`Project Title`, `Section Name`, or `REPLACE` comments)
- [ ] Single `<h1>` on Beat 0 followed by `<h2>` headings; semantic `<header>`, `<main>`, `<section>` (plus `<nav>` when a back link is configured), and skip link present
- [ ] `alt` text is descriptive and unique across `crossfade` pairs and `triptych` panels (not `"Slide 12"` or duplicated)
- [ ] Beat 0 hero image uses `loading="eager" fetchpriority="high"`; subsequent slides use `loading="lazy"`
- [ ] Reduced-motion (`prefers-reduced-motion: reduce`) and reduced-transparency (`prefers-reduced-transparency: reduce`) styles are intact

## 4. Editorial review

The script cannot judge narrative quality — this is where human/agent editorial review matters most:

- [ ] Does the opening hook a reader who never saw the live talk?
- [ ] Do text-only beats earn their vertical space, or should any be tightened or combined?
- [ ] Do `dramatic` beats land as genuine peaks rather than oversized filler?
- [ ] Does every `crossfade` caption explain *what shifted and why*, rather than merely describing pixels?
- [ ] Does the closing beat resolve the argument rather than stopping abruptly on the last slide?

## Summary format

Present a short status table (`Category | Status | Notes`), followed by **"Can fix now"** (safe immediate edits) and **"Needs your input"** (editorial or aesthetic choices).
