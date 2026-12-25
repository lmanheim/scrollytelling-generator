#!/usr/bin/env python3
"""
Build script for scrollytelling-generator.

Reads BEATS JSON (and optional design-system JSON) from a storyboard HTML file,
validates structure, and assembles either:
  - Standalone HTML (default, --format html)
  - An Astro page targeting ScrollytellingLayout (--format astro)

Usage:
    python3 build.py storyboard.html [--output scrollytelling.html] [--validate]
    python3 build.py storyboard.html --scaffold custom-scaffold.html
    python3 build.py storyboard.html --format astro --output talk.astro \\
        --title "My Talk" --layout-import "../../layouts/ScrollytellingLayout.astro" \\
        --slides-import "../../assets/slides/my-talk" --slide-ext png
"""

import argparse
import json
import os
import re
import sys
from html import escape


SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SKILL_DIR = os.path.dirname(SCRIPT_DIR)
DEFAULT_SCAFFOLD = os.path.join(SKILL_DIR, "templates", "base-scaffold.html")

VALID_BEAT_TYPES = {
    "text-only",
    "dramatic",
    "brief",
    "slide",
    "cinematic",
    "slide-overlay",
    "crossfade",
    "triptych",
    "split-side",
    "stacked",
    "break",
}

IMAGE_BEAT_TYPES = {
    "slide",
    "cinematic",
    "slide-overlay",
    "crossfade",
    "triptych",
    "split-side",
    "stacked",
}

LEGACY_VAR_ALIASES = {
    "--gold": "--accent",
    "--gold-light": "--accent-light",
    "--gold-dim": "--accent-dim",
    "--serif": "--font-display",
    "--body": "--font-body",
}

PROBE_EXTENSIONS = ("png", "jpg", "jpeg", "webp")


def esc(value):
    """Escape plain text or HTML attribute values safely."""
    return escape(str(value or ""), quote=True)


def slugify(value):
    """Turn arbitrary text into a safe HTML id fragment."""
    slug = re.sub(r"[^a-z0-9]+", "-", str(value or "").lower()).strip("-")
    return slug or "item"


def strip_html(text):
    """Remove inline HTML tags for plain-text fallbacks (e.g. aria-label, title)."""
    return re.sub(r"<[^>]+>", "", str(text or "")).strip()


# ── Slide path resolution ──

class SlideResolver:
    """Resolve slide numbers to relative paths or basenames across png/jpg/jpeg/webp."""

    def __init__(self, base_dir=None, slide_ext=None):
        self.base_dir = base_dir
        self.explicit_ext = slide_ext.lstrip(".") if slide_ext else None
        self.manifest = {}
        self.default_ext = self.explicit_ext or "png"

        if base_dir:
            manifest_path = os.path.join(base_dir, "slides-data.json")
            if os.path.isfile(manifest_path):
                try:
                    with open(manifest_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    for item in data.get("slides", []):
                        num = item.get("number")
                        img = item.get("image")
                        if isinstance(num, int) and img:
                            self.manifest[num] = img
                    if not self.explicit_ext:
                        fmt = data.get("metadata", {}).get("image_format", "")
                        if fmt in PROBE_EXTENSIONS:
                            self.default_ext = fmt
                except (OSError, json.JSONDecodeError):
                    pass

    def path(self, n):
        """Return relative slide image path for standalone HTML (e.g., slides/slide-001.png)."""
        if not self.explicit_ext and n in self.manifest:
            return self.manifest[n]

        if self.base_dir and not self.explicit_ext:
            for ext in PROBE_EXTENSIONS:
                candidate = f"slides/slide-{n:03d}.{ext}"
                if os.path.isfile(os.path.join(self.base_dir, candidate)):
                    return candidate

        return f"slides/slide-{n:03d}.{self.default_ext}"

    def filename(self, n):
        """Return slide image basename for Astro imports (e.g., slide-001.png)."""
        return os.path.basename(self.path(n))


# ── Extraction helpers ──

def read_storyboard_html(storyboard_path):
    with open(storyboard_path, "r", encoding="utf-8") as f:
        return f.read()


def extract_json_script(html_text, script_id, required=False):
    """Extract and parse a <script type="application/json" id="..."> block."""
    pattern = (
        r'<script[^>]*\bid="' + re.escape(script_id) + r'"[^>]*>\s*(.*?)\s*</script>'
    )
    match = re.search(pattern, html_text, re.DOTALL)
    if not match:
        if required:
            print(
                f'Error: Could not find <script type="application/json" id="{script_id}"> in storyboard.',
                file=sys.stderr,
            )
            sys.exit(1)
        return None, None

    try:
        return json.loads(match.group(1)), None
    except json.JSONDecodeError as e:
        if required:
            print(f"Error: Invalid JSON in #{script_id}: {e}", file=sys.stderr)
            sys.exit(1)
        return None, str(e)


def extract_storyboard_title(html_text):
    """Extract a clean default title from the storyboard's <title> tag."""
    match = re.search(r"<title>(.*?)</title>", html_text, re.DOTALL | re.IGNORECASE)
    if not match:
        return ""
    raw = strip_html(match.group(1)).strip()
    raw = re.sub(r"^Storyboard\s*[—\-:]\s*", "", raw, flags=re.IGNORECASE).strip()
    if raw.lower() == "project title":
        return ""
    return raw


def parse_body_paragraphs(body):
    """Split body text on newlines into non-empty paragraph strings."""
    if not body:
        return []
    return [p.strip() for p in str(body).split("\n") if p.strip()]


def parse_captions(body):
    """Parse 'Caption 1: ...' / 'Caption 2: ...' from crossfade body text."""
    paragraphs = parse_body_paragraphs(body)
    cap1, cap2 = "", ""
    for p in paragraphs:
        if re.match(r"^Caption\s*1\s*:", p, re.IGNORECASE):
            cap1 = re.sub(r"^Caption\s*1\s*:\s*", "", p, flags=re.IGNORECASE).strip()
        elif re.match(r"^Caption\s*2\s*:", p, re.IGNORECASE):
            cap2 = re.sub(r"^Caption\s*2\s*:\s*", "", p, flags=re.IGNORECASE).strip()
    if not cap1 and not cap2 and len(paragraphs) >= 2:
        cap1, cap2 = paragraphs[0], paragraphs[1]
    return cap1, cap2


def parse_panels(body):
    """Parse 'Panel 1: ...' / 'Panel 2: ...' / 'Panel 3: ...' from triptych body text."""
    paragraphs = parse_body_paragraphs(body)
    panels = []
    for p in paragraphs:
        match = re.match(r"^Panel\s*[1-3]\s*:\s*(.*)$", p, re.IGNORECASE)
        if match:
            panels.append(match.group(1).strip())
    if not panels and paragraphs:
        panels = paragraphs[:3]
    return panels


def resolve_crossfade_alts(beat):
    """Return distinct (alt_from, alt_to) strings from string or list alt field."""
    alt = beat.get("alt", "")
    slides = beat.get("slides", [])
    if isinstance(alt, list):
        alt_from = str(alt[0]).strip() if len(alt) > 0 else ""
        alt_to = str(alt[1]).strip() if len(alt) > 1 else ""
        if not alt_from and len(slides) > 0:
            alt_from = f"Slide {slides[0]} (before)"
        if not alt_to:
            alt_to = f"Slide {slides[1]} (after)" if len(slides) > 1 else f"{alt_from} (after)"
        return alt_from, alt_to

    alt_str = str(alt or "").strip()
    if not alt_str:
        s0 = slides[0] if len(slides) > 0 else 1
        s1 = slides[1] if len(slides) > 1 else 2
        return f"Slide {s0} (before)", f"Slide {s1} (after)"

    if ". " in alt_str:
        parts = alt_str.split(". ", 1)
        return parts[0].strip(), parts[1].strip()

    return f"{alt_str} (before)", f"{alt_str} (after)"


def resolve_triptych_alts(beat):
    """Return 3 distinct alt strings for triptych panels from string or list alt field."""
    alt = beat.get("alt", "")
    slides = beat.get("slides", [])
    if isinstance(alt, list):
        result = []
        for i in range(3):
            if i < len(alt) and str(alt[i]).strip():
                result.append(str(alt[i]).strip())
            elif i < len(slides):
                result.append(f"Panel {i + 1}: Slide {slides[i]}")
            else:
                result.append(f"Panel {i + 1}")
        return result

    alt_str = str(alt or "").strip()
    if not alt_str:
        return [
            f"Panel {i + 1}: Slide {slides[i]}" if i < len(slides) else f"Panel {i + 1}"
            for i in range(3)
        ]
    return [f"{alt_str} — panel {i + 1}" for i in range(3)]


def resolve_single_alt(beat):
    """Return single image alt string from string or list alt field."""
    alt = beat.get("alt", "")
    if isinstance(alt, list):
        alt = alt[0] if alt else ""
    alt_str = str(alt or "").strip()
    if alt_str:
        return alt_str
    slides = beat.get("slides", [])
    return f"Slide {slides[0]}" if slides else ""


def resolve_crossfade_labels(beat):
    """Return (from_label, to_label) for crossfade segmented pill controls."""
    labels = beat.get("labels")
    if isinstance(labels, list) and len(labels) >= 2:
        a = str(labels[0]).strip() or "Before"
        b = str(labels[1]).strip() or "After"
        return a, b
    return "Before", "After"


# ── Standalone HTML Beat Builders ──

def render_closing_extras(beat, indent="      "):
    """Render optional closing CTA button (.close-back-link) and colophon (.close-colophon)."""
    out = ""
    cta = beat.get("cta")
    if isinstance(cta, dict) and cta.get("label") and cta.get("href"):
        out += (
            f'{indent}<a class="close-back-link" href="{esc(cta["href"])}">'
            f'{esc(cta["label"])} <span aria-hidden="true">&rarr;</span></a>\n'
        )
    colophon = beat.get("colophon")
    if colophon:
        out += f'{indent}<p class="close-colophon">{colophon}</p>\n'
    return out


def render_scroll_hint(indent="    "):
    return (
        f'{indent}<div class="scroll-hint" aria-hidden="true">\n'
        f'{indent}  <span>Scroll to explore</span>\n'
        f'{indent}  <span class="scroll-hint__line"></span>\n'
        f'{indent}</div>\n'
    )


def build_html_text(beat, ctx, variant=""):
    headline = beat.get("headline", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    section = esc(beat.get("section", ""))
    is_first = ctx["index"] == 0
    heading_tag = "h1" if is_first and not ctx["has_h1"] else "h2"
    if heading_tag == "h1" and headline:
        ctx["has_h1"] = True

    cls = f"beat-text {variant}".strip()
    inner = ""
    if headline:
        inner += (
            f'      <div class="reveal">\n'
            f'        <{heading_tag} class="display-text">{headline}</{heading_tag}>\n'
            f'      </div>\n'
        )

    extras = render_closing_extras(beat, indent="        ")
    for idx, p in enumerate(paragraphs):
        delay = f" reveal-d{min(idx + 1, 3)}"
        is_last_p = idx == len(paragraphs) - 1
        inner += f'      <div class="reveal{delay}">\n'
        inner += f'        <p class="body-text">{p}</p>\n'
        if is_last_p and extras:
            inner += extras
            extras = ""
        inner += "      </div>\n"

    if extras:
        inner += f'      <div class="reveal reveal-d1">\n{extras}      </div>\n'

    hint = render_scroll_hint("    ") if is_first else ""
    return (
        f'  <section class="{cls}" data-section="{section}">\n'
        f'    <div class="beat-text-inner">\n'
        f'{inner}'
        f'    </div>\n'
        f'{hint}'
        f'  </section>\n'
    )


def build_html_slide(beat, ctx, cinematic=False):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = esc(resolve_single_alt(beat))
    body = beat.get("body", "")
    is_hero = ctx["index"] == 0 and not cinematic
    img = esc(ctx["resolver"].path(slides[0])) if slides else ""

    if is_hero:
        ctx["has_h1"] = True
        page_title = esc(ctx["title"])
        aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or "Title slide")
        return (
            f'  <section class="beat-slide beat-slide--hero" data-section="{section}" aria-label="{aria_label}">\n'
            f'    <h1 class="visually-hidden">{page_title}</h1>\n'
            f'    <div class="slide-frame">\n'
            f'      <img src="{img}" alt="{alt_text}" loading="eager" fetchpriority="high">\n'
            f'    </div>\n'
            f'{render_scroll_hint("    ")}'
            f'  </section>\n'
        )

    cls = "beat-slide cinematic" if cinematic else "beat-slide"
    loading = 'loading="eager" fetchpriority="high"' if ctx["index"] == 0 else 'loading="lazy"'
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or resolve_single_alt(beat) or "Slide")

    out = f'  <section class="{cls}" data-section="{section}" aria-label="{aria_label}">\n'
    if ctx["index"] == 0 and not ctx["has_h1"]:
        ctx["has_h1"] = True
        out += f'    <h1 class="visually-hidden">{esc(ctx["title"])}</h1>\n'
    out += (
        f'    <div class="slide-frame">\n'
        f'      <img src="{img}" alt="{alt_text}" {loading}>\n'
        f'    </div>\n'
    )
    paragraphs = parse_body_paragraphs(body)
    if paragraphs:
        out += '    <div class="slide-caption">\n'
        for p in paragraphs:
            out += f'      <p>{p}</p>\n'
        out += '    </div>\n'
    if ctx["index"] == 0:
        out += render_scroll_hint("    ")
    out += '  </section>\n'
    return out


def build_html_slide_overlay(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = esc(resolve_single_alt(beat))
    label = beat.get("label", "")
    headline = beat.get("headline", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    img = esc(ctx["resolver"].path(slides[0])) if slides else ""

    ctx["overlay_count"] += 1
    caption_id = esc(f"overlay-commentary-{ctx['overlay_count']}-{slugify(strip_html(headline) or section)}")
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or strip_html(headline) or section or "Slide with commentary")

    out = f'  <section class="beat-slide-overlay" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="overlay-sticky">\n'
    out += '      <div class="overlay-stage">\n'
    out += '        <div class="overlay-media">\n'
    out += f'          <img src="{img}" alt="{alt_text}" loading="lazy">\n'
    out += '        </div>\n'
    out += f'        <div class="overlay-caption" id="{caption_id}" data-overlay-caption>\n'
    if label:
        out += f'          <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'          <h2 class="overlay-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'          <p class="overlay-body">{p}</p>\n'
    out += '        </div>\n'
    out += '      </div>\n'
    out += (
        f'      <button type="button" class="overlay-toggle" data-overlay-toggle '
        f'aria-controls="{caption_id}" aria-expanded="true">Hide commentary</button>\n'
    )
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_html_crossfade(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    img_from = esc(ctx["resolver"].path(slides[0])) if len(slides) > 0 else ""
    img_to = esc(ctx["resolver"].path(slides[1])) if len(slides) > 1 else ""
    alt_from, alt_to = resolve_crossfade_alts(beat)
    cap1, cap2 = parse_captions(beat.get("body", ""))
    lbl_from, lbl_to = resolve_crossfade_labels(beat)
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or f"{section} comparison")
    toggle_label = esc(f"Compare {lbl_from} and {lbl_to} views")

    out = f'  <section class="beat-crossfade" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="crossfade-sticky">\n'
    out += f'      <div class="crossfade-toggle" role="group" aria-label="{toggle_label}">\n'
    out += f'        <button type="button" class="crossfade-pill" data-crossfade-target="from" aria-pressed="true">{esc(lbl_from)}</button>\n'
    out += f'        <button type="button" class="crossfade-pill" data-crossfade-target="to" aria-pressed="false">{esc(lbl_to)}</button>\n'
    out += '      </div>\n'
    out += '      <div class="crossfade-stage">\n'
    out += '        <div class="crossfade-image-area">\n'
    out += f'          <img class="crossfade-from" src="{img_from}" alt="{esc(alt_from)}" loading="lazy">\n'
    out += f'          <img class="crossfade-to" src="{img_to}" alt="{esc(alt_to)}" loading="lazy">\n'
    out += '        </div>\n'
    out += '      </div>\n'
    if cap1 or cap2:
        out += '      <div class="crossfade-caption-area">\n'
        if cap1:
            out += f'        <div class="crossfade-caption crossfade-caption-from">\n          <p>{cap1}</p>\n        </div>\n'
        if cap2:
            out += f'        <div class="crossfade-caption crossfade-caption-to">\n          <p>{cap2}</p>\n        </div>\n'
        out += '      </div>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_html_triptych(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    label = beat.get("label", "")
    panels = parse_panels(beat.get("body", ""))
    panel_alts = resolve_triptych_alts(beat)
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or label or f"{section} comparison")

    out = f'  <section class="beat-triptych" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="triptych-inner">\n'
    if label:
        out += f'      <div class="triptych-label reveal">{esc(label)}</div>\n'
    out += '      <div class="triptych-grid">\n'
    for i in range(3):
        delay = f"reveal-d{i + 1}"
        img = esc(ctx["resolver"].path(slides[i])) if i < len(slides) else ""
        panel_alt = esc(panel_alts[i])
        panel_text = panels[i] if i < len(panels) else ""
        out += f'        <div class="triptych-card reveal {delay}">\n'
        out += '          <div class="triptych-image">\n'
        out += f'            <img src="{img}" alt="{panel_alt}" loading="lazy">\n'
        out += '          </div>\n'
        if panel_text:
            out += f'          <p class="triptych-desc">{panel_text}</p>\n'
        out += '        </div>\n'
    out += '      </div>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_html_split_side(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = esc(resolve_single_alt(beat))
    headline = beat.get("headline", "")
    label = beat.get("label", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    reversed_layout = bool(beat.get("reversed", False))

    img = esc(ctx["resolver"].path(slides[0])) if slides else ""
    cls = "beat-split-side reversed" if reversed_layout else "beat-split-side"

    out = f'  <section class="{cls}" data-section="{section}">\n'
    out += '    <div class="split-image">\n'
    out += '      <div class="slide-frame">\n'
    out += f'        <img src="{img}" alt="{alt_text}" loading="lazy">\n'
    out += '      </div>\n'
    out += '    </div>\n'
    out += '    <div class="split-text">\n'
    if label:
        out += f'      <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'      <h2 class="split-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'      <p class="split-body">{p}</p>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_html_stacked(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = esc(resolve_single_alt(beat))
    headline = beat.get("headline", "")
    label = beat.get("label", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    img = esc(ctx["resolver"].path(slides[0])) if slides else ""

    out = f'  <section class="beat-stacked" data-section="{section}">\n'
    out += '    <div class="split-image">\n'
    out += '      <div class="slide-frame">\n'
    out += f'        <img src="{img}" alt="{alt_text}" loading="lazy">\n'
    out += '      </div>\n'
    out += '    </div>\n'
    out += '    <div class="split-text">\n'
    if label:
        out += f'      <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'      <h2 class="split-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'      <p class="split-body">{p}</p>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_html_break(beat, ctx):
    sn = esc(str(beat.get("sn", "")).upper())
    return (
        '  <div class="section-break" role="separator" aria-hidden="true">\n'
        '    <div class="section-break-inner">\n'
        '      <div class="section-break-line"></div>\n'
        f'      <div class="section-break-num">{sn}</div>\n'
        '      <div class="section-break-line"></div>\n'
        '    </div>\n'
        '  </div>\n'
    )


HTML_BUILDERS = {
    "text-only": lambda b, c: build_html_text(b, c, ""),
    "dramatic": lambda b, c: build_html_text(b, c, "dramatic"),
    "brief": lambda b, c: build_html_text(b, c, "brief"),
    "slide": lambda b, c: build_html_slide(b, c, cinematic=False),
    "cinematic": lambda b, c: build_html_slide(b, c, cinematic=True),
    "slide-overlay": build_html_slide_overlay,
    "crossfade": build_html_crossfade,
    "triptych": build_html_triptych,
    "split-side": build_html_split_side,
    "stacked": build_html_stacked,
    "break": build_html_break,
}


# ── Design system & scaffold assembly (HTML mode) ──

def normalize_fonts_link(fonts_link):
    """Accept either a full <link ...> tag or a Google Fonts URL and ensure display=swap."""
    raw = str(fonts_link or "").strip()
    if not raw:
        return ""
    if raw.startswith("http://") or raw.startswith("https://"):
        url = raw
        if "fonts.googleapis.com" in url and "display=" not in url:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}display=swap"
        return f'<link href="{esc(url)}" rel="stylesheet">'
    if "fonts.googleapis.com" in raw and "display=" not in raw:
        raw = re.sub(
            r'(href=["\'][^"\']+)(["\'])',
            lambda m: m.group(1) + ("&" if "?" in m.group(1) else "?") + "display=swap" + m.group(2),
            raw,
            count=1,
        )
    return raw


def build_header_html(design_system, page_title):
    """Build either the translucent top header or a floating section indicator."""
    header_cfg = design_system.get("header", True)
    enabled = True
    brand_title = design_system.get("brandTitle") or page_title
    brand_href = design_system.get("brandHref")
    back_label = design_system.get("backLabel")
    back_href = design_system.get("backHref")

    if isinstance(header_cfg, bool):
        enabled = header_cfg
    elif isinstance(header_cfg, dict):
        enabled = header_cfg.get("enabled", True)
        brand_title = header_cfg.get("brandTitle", brand_title)
        brand_href = header_cfg.get("brandHref", brand_href)
        back_label = header_cfg.get("backLabel", back_label)
        back_href = header_cfg.get("backHref", back_href)

    if not enabled:
        return '  <div class="section-ind section-ind--floating" id="sectionInd" aria-hidden="true"></div>'

    if brand_href:
        brand_el = f'<a class="talk-header__brand" href="{esc(brand_href)}">{esc(brand_title)}</a>'
    else:
        brand_el = f'<span class="talk-header__brand">{esc(brand_title)}</span>'

    if back_label and back_href:
        trailing_el = (
            '      <nav aria-label="Story navigation">\n'
            f'        <a class="talk-header__back" href="{esc(back_href)}">'
            f'<span aria-hidden="true">&larr;</span> {esc(back_label)}</a>\n'
            '      </nav>'
        )
    else:
        trailing_el = '      <div aria-hidden="true"></div>'

    return (
        '  <header class="talk-header">\n'
        '    <div class="talk-header__inner">\n'
        f'      {brand_el}\n'
        '      <div class="section-ind" id="sectionInd" aria-hidden="true"></div>\n'
        f'{trailing_el}\n'
        '    </div>\n'
        '  </header>'
    )


def apply_design_system(scaffold, design_system, page_title, page_description):
    """Apply theme polarity, frame style, header, fonts, meta tags, and CSS variable overrides."""
    ds = design_system or {}
    mode = ds.get("mode", "dark")
    if mode not in ("dark", "light"):
        mode = "dark"
    frame_style = ds.get("frameStyle", "elevated")
    if frame_style not in ("elevated", "hairline", "flat"):
        frame_style = "elevated"

    # Update <html> attributes
    if re.search(r'<html\b[^>]*>', scaffold):
        def patch_html_tag(match):
            tag = match.group(0)
            if 'data-theme=' in tag:
                tag = re.sub(r'data-theme="[^"]*"', f'data-theme="{mode}"', tag)
            else:
                tag = tag[:-1] + f' data-theme="{mode}">'
            if 'data-frame=' in tag:
                tag = re.sub(r'data-frame="[^"]*"', f'data-frame="{frame_style}"', tag)
            else:
                tag = tag[:-1] + f' data-frame="{frame_style}">'
            return tag
        scaffold = re.sub(r'<html\b[^>]*>', patch_html_tag, scaffold, count=1)

    # Update <title>, description, theme-color
    scaffold = re.sub(
        r"<title>.*?</title>",
        f"<title>{esc(page_title)}</title>",
        scaffold,
        count=1,
        flags=re.DOTALL,
    )
    scaffold = re.sub(
        r'<meta\s+name="description"\s+content="[^"]*">',
        f'<meta name="description" content="{esc(page_description)}">',
        scaffold,
        count=1,
    )

    css_vars = ds.get("css_vars", {}) or {}
    normalized_vars = {}
    for k, v in css_vars.items():
        canonical = LEGACY_VAR_ALIASES.get(k, k)
        normalized_vars[canonical] = v

    default_theme_color = "#ebe7de" if mode == "light" else "#0a0810"
    theme_color = normalized_vars.get("--bg-hero") or normalized_vars.get("--bg") or default_theme_color
    scaffold = re.sub(
        r'<meta\s+name="theme-color"\s+content="[^"]*">',
        f'<meta name="theme-color" content="{esc(theme_color)}">',
        scaffold,
        count=1,
    )

    # Replace fonts link
    fonts_tag = normalize_fonts_link(ds.get("fonts_link", ""))
    if fonts_tag:
        if "<!-- BUILD:FONTS -->" in scaffold:
            scaffold = re.sub(
                r"<!-- BUILD:FONTS -->.*?<!-- /BUILD:FONTS -->",
                fonts_tag,
                scaffold,
                count=1,
                flags=re.DOTALL,
            )
        else:
            scaffold = re.sub(
                r'<link[^>]*fonts\.googleapis\.com/css[^>]*>',
                fonts_tag,
                scaffold,
                count=1,
            )
    else:
        scaffold = scaffold.replace("<!-- BUILD:FONTS -->\n  ", "").replace("\n  <!-- /BUILD:FONTS -->", "")

    # Inject CSS variable overrides with higher specificity than :root and html[data-theme="light"]
    if normalized_vars:
        lines = [f"      {k}: {v};" for k, v in normalized_vars.items()]
        override_block = "    html[data-theme] {\n" + "\n".join(lines) + "\n    }"
        if "/* BUILD:DESIGN_OVERRIDES */" in scaffold:
            scaffold = scaffold.replace("/* BUILD:DESIGN_OVERRIDES */", override_block, 1)
        else:
            # Compatibility fallback for custom scaffolds without the marker
            for var_name, var_value in normalized_vars.items():
                pattern = re.escape(var_name) + r"\s*:\s*[^;]+;"
                scaffold = re.sub(pattern, f"{var_name}: {var_value};", scaffold)
    else:
        scaffold = scaffold.replace("    /* BUILD:DESIGN_OVERRIDES */\n", "")

    # Replace header block
    if "<!-- BUILD:HEADER -->" in scaffold:
        header_html = build_header_html(ds, page_title)
        scaffold = re.sub(
            r"<!-- BUILD:HEADER -->.*?<!-- /BUILD:HEADER -->",
            header_html,
            scaffold,
            count=1,
            flags=re.DOTALL,
        )

    # Strip any leftover REPLACE comments from custom scaffolds
    scaffold = re.sub(r"<!--\s*REPLACE:.*?-->\s*", "", scaffold)
    scaffold = re.sub(r"/\*\s*REPLACE:.*?\*/\s*", "", scaffold)

    return scaffold


def assemble_html(beats, scaffold_path, design_system, resolver, page_title, page_description, use_design_system=True):
    """Assemble standalone production HTML."""
    with open(scaffold_path, "r", encoding="utf-8") as f:
        scaffold = f.read()

    if use_design_system:
        scaffold = apply_design_system(scaffold, design_system, page_title, page_description)
    else:
        # Still populate title cleanly even when using a custom --scaffold
        scaffold = re.sub(
            r"<title>.*?</title>",
            f"<title>{esc(page_title)}</title>",
            scaffold,
            count=1,
            flags=re.DOTALL,
        )

    ctx = {
        "index": 0,
        "has_h1": False,
        "overlay_count": 0,
        "resolver": resolver,
        "title": page_title,
    }

    content_parts = []
    for i, beat in enumerate(beats):
        ctx["index"] = i
        if beat.get("status") == "proposed" and beat.get("type") != "break":
            label = strip_html(beat.get("headline") or beat.get("type") or f"beat {i}")
            print(f"Warning: Beat '{label}' is still 'proposed', not 'confirmed'.", file=sys.stderr)
        beat_type = beat.get("type", "")
        builder = HTML_BUILDERS.get(beat_type)
        if not builder:
            print(f"Warning: Unknown beat type '{beat_type}', skipping.", file=sys.stderr)
            content_parts.append(f"  <!-- Unknown beat type: {esc(beat_type)} -->\n")
        else:
            content_parts.append(builder(beat, ctx))

    content_html = "\n".join(content_parts)

    if "<!-- BUILD:BEATS -->" in scaffold:
        return scaffold.replace("<!-- BUILD:BEATS -->", content_html.rstrip("\n"), 1)

    legacy_pattern = r"<!-- ═+\s*\n\s*BEAT CONTENT GOES HERE.*?═+ -->"
    match = re.search(legacy_pattern, scaffold, re.DOTALL)
    if match:
        return scaffold[:match.start()] + content_html + scaffold[match.end():]

    return scaffold.replace("</body>", content_html + "\n</body>")


# ── Astro Output Mode (--format astro) ──

def slide_var(n):
    return f"slide{n:03d}"


def astro_picture(slide_num, alt_text, widths, sizes, loading="lazy", fetchpriority=None, css_class=None, indent="    "):
    attrs = [
        f"src={{{slide_var(slide_num)}}}",
        f'alt="{esc(alt_text)}"',
        "formats={['avif', 'webp']}",
        'fallbackFormat="webp"',
        f"widths={{{widths}}}",
        f'sizes="{esc(sizes)}"',
    ]
    if css_class:
        attrs.append(f'class="{esc(css_class)}"')
    attrs.append(f'loading="{loading}"')
    if fetchpriority:
        attrs.append(f'fetchpriority="{fetchpriority}"')

    lines = [f"{indent}<Picture"]
    for attr in attrs:
        lines.append(f"{indent}  {attr}")
    lines.append(f"{indent}/>")
    return "\n".join(lines) + "\n"


def build_astro_text(beat, ctx, variant=""):
    headline = beat.get("headline", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    section = esc(beat.get("section", ""))
    is_first = ctx["index"] == 0
    heading_tag = "h1" if is_first and not ctx["has_h1"] else "h2"
    if heading_tag == "h1" and headline:
        ctx["has_h1"] = True

    cls = f"beat-text {variant}".strip()
    inner = ""
    if headline:
        inner += (
            f'      <div class="reveal">\n'
            f'        <{heading_tag} class="display-text">{headline}</{heading_tag}>\n'
            f'      </div>\n'
        )

    extras = render_closing_extras(beat, indent="        ")
    for idx, p in enumerate(paragraphs):
        delay = f" reveal-d{min(idx + 1, 3)}"
        is_last_p = idx == len(paragraphs) - 1
        inner += f'      <div class="reveal{delay}">\n'
        inner += f'        <p class="body-text">{p}</p>\n'
        if is_last_p and extras:
            inner += extras
            extras = ""
        inner += "      </div>\n"

    if extras:
        inner += f'      <div class="reveal reveal-d1">\n{extras}      </div>\n'

    hint = render_scroll_hint("    ") if is_first else ""
    return (
        f'  <section class="{cls}" data-section="{section}">\n'
        f'    <div class="beat-text-inner">\n'
        f'{inner}'
        f'    </div>\n'
        f'{hint}'
        f'  </section>\n'
    )


def build_astro_slide(beat, ctx, cinematic=False):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = resolve_single_alt(beat)
    body = beat.get("body", "")
    is_hero = ctx["index"] == 0 and not cinematic
    s_num = slides[0] if slides else 1

    if is_hero:
        ctx["has_h1"] = True
        aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or "Title slide")
        pic = astro_picture(
            s_num, alt_text, widths="[640, 1280, 1920]", sizes="100vw",
            loading="eager", fetchpriority="high", indent="    ",
        )
        return (
            f'  <section class="beat-slide beat-slide--hero" data-section="{section}" aria-label="{aria_label}">\n'
            f'    <h1 class="visually-hidden">{esc(ctx["title"])}</h1>\n'
            f'{pic}'
            f'{render_scroll_hint("    ")}'
            f'  </section>\n'
        )

    cls = "beat-slide cinematic" if cinematic else "beat-slide"
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or alt_text or "Slide")
    pic = astro_picture(
        s_num, alt_text, widths="[640, 1280, 1920]",
        sizes="100vw" if cinematic else "(max-width: 1080px) 100vw, 1040px",
        loading="eager" if ctx["index"] == 0 else "lazy",
        fetchpriority="high" if ctx["index"] == 0 else None,
        indent="    ",
    )
    out = f'  <section class="{cls}" data-section="{section}" aria-label="{aria_label}">\n'
    if ctx["index"] == 0 and not ctx["has_h1"]:
        ctx["has_h1"] = True
        out += f'    <h1 class="visually-hidden">{esc(ctx["title"])}</h1>\n'
    out += pic
    paragraphs = parse_body_paragraphs(body)
    if paragraphs:
        out += '    <div class="slide-caption">\n'
        for p in paragraphs:
            out += f'      <p>{p}</p>\n'
        out += '    </div>\n'
    if ctx["index"] == 0:
        out += render_scroll_hint("    ")
    out += '  </section>\n'
    return out


def build_astro_slide_overlay(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = resolve_single_alt(beat)
    label = beat.get("label", "")
    headline = beat.get("headline", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    s_num = slides[0] if slides else 1

    ctx["overlay_count"] += 1
    caption_id = esc(f"overlay-commentary-{ctx['overlay_count']}-{slugify(strip_html(headline) or section)}")
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or strip_html(headline) or section or "Slide with commentary")

    out = f'  <section class="beat-slide-overlay" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="overlay-sticky">\n'
    out += '      <div class="overlay-stage">\n'
    out += astro_picture(
        s_num, alt_text, widths="[640, 1280, 1920]",
        sizes="(max-width: 960px) 100vw, 920px", loading="lazy", indent="        ",
    )
    out += f'        <div class="overlay-caption" id="{caption_id}" data-overlay-caption>\n'
    if label:
        out += f'          <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'          <h2 class="overlay-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'          <p class="overlay-body">{p}</p>\n'
    out += '        </div>\n'
    out += '      </div>\n'
    out += (
        '      <button\n'
        '        type="button"\n'
        '        class="overlay-toggle"\n'
        '        data-overlay-toggle\n'
        f'        aria-controls="{caption_id}"\n'
        '        aria-expanded="true"\n'
        '      >\n'
        '        Hide commentary\n'
        '      </button>\n'
    )
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_astro_crossfade(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    s_from = slides[0] if len(slides) > 0 else 1
    s_to = slides[1] if len(slides) > 1 else 2
    alt_from, alt_to = resolve_crossfade_alts(beat)
    cap1, cap2 = parse_captions(beat.get("body", ""))
    lbl_from, lbl_to = resolve_crossfade_labels(beat)
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or f"{section} comparison")
    toggle_label = esc(f"Compare {lbl_from} and {lbl_to} views")

    out = f'  <section class="beat-crossfade" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="crossfade-sticky">\n'
    out += f'      <div class="crossfade-toggle" role="group" aria-label="{toggle_label}">\n'
    out += (
        '        <button type="button" class="crossfade-pill" data-crossfade-target="from" aria-pressed="true">\n'
        f'          {esc(lbl_from)}\n'
        '        </button>\n'
    )
    out += (
        '        <button type="button" class="crossfade-pill" data-crossfade-target="to" aria-pressed="false">\n'
        f'          {esc(lbl_to)}\n'
        '        </button>\n'
    )
    out += '      </div>\n'
    out += '      <div class="crossfade-stage">\n'
    out += '        <div class="crossfade-image-area">\n'
    out += astro_picture(
        s_from, alt_from, widths="[640, 1280, 1920]",
        sizes="(max-width: 1000px) 100vw, 960px", css_class="crossfade-from",
        loading="lazy", indent="          ",
    )
    out += astro_picture(
        s_to, alt_to, widths="[640, 1280, 1920]",
        sizes="(max-width: 1000px) 100vw, 960px", css_class="crossfade-to",
        loading="lazy", indent="          ",
    )
    out += '        </div>\n'
    out += '      </div>\n'
    if cap1 or cap2:
        out += '      <div class="crossfade-caption-area">\n'
        if cap1:
            out += f'        <div class="crossfade-caption crossfade-caption-from">\n          <p>{cap1}</p>\n        </div>\n'
        if cap2:
            out += f'        <div class="crossfade-caption crossfade-caption-to">\n          <p>{cap2}</p>\n        </div>\n'
        out += '      </div>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_astro_triptych(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    label = beat.get("label", "")
    panels = parse_panels(beat.get("body", ""))
    panel_alts = resolve_triptych_alts(beat)
    aria_label = esc(beat.get("ariaLabel") or beat.get("aria_label") or label or f"{section} comparison")

    out = f'  <section class="beat-triptych" data-section="{section}" aria-label="{aria_label}">\n'
    out += '    <div class="triptych-inner">\n'
    if label:
        out += f'      <div class="triptych-label reveal">{esc(label)}</div>\n'
    out += '      <div class="triptych-grid">\n'
    for i in range(3):
        delay = f"reveal-d{i + 1}"
        s_num = slides[i] if i < len(slides) else 1
        panel_text = panels[i] if i < len(panels) else ""
        out += f'        <div class="triptych-card reveal {delay}">\n'
        out += '          <div class="triptych-image">\n'
        out += astro_picture(
            s_num, panel_alts[i], widths="[400, 720]",
            sizes="(max-width: 900px) 100vw, 30vw", loading="lazy", indent="            ",
        )
        out += '          </div>\n'
        if panel_text:
            out += f'          <p class="triptych-desc">{panel_text}</p>\n'
        out += '        </div>\n'
    out += '      </div>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_astro_split_side(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = resolve_single_alt(beat)
    headline = beat.get("headline", "")
    label = beat.get("label", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    reversed_layout = bool(beat.get("reversed", False))
    s_num = slides[0] if slides else 1
    cls = "beat-split-side reversed" if reversed_layout else "beat-split-side"

    out = f'  <section class="{cls}" data-section="{section}">\n'
    out += '    <div class="split-image">\n'
    out += astro_picture(
        s_num, alt_text, widths="[640, 1100]",
        sizes="(max-width: 900px) 100vw, 58vw", loading="lazy", indent="      ",
    )
    out += '    </div>\n'
    out += '    <div class="split-text">\n'
    if label:
        out += f'      <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'      <h2 class="split-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'      <p class="split-body">{p}</p>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


def build_astro_stacked(beat, ctx):
    slides = beat.get("slides", [])
    section = esc(beat.get("section", ""))
    alt_text = resolve_single_alt(beat)
    headline = beat.get("headline", "")
    label = beat.get("label", "")
    paragraphs = parse_body_paragraphs(beat.get("body", ""))
    s_num = slides[0] if slides else 1

    out = f'  <section class="beat-stacked" data-section="{section}">\n'
    out += '    <div class="split-image">\n'
    out += astro_picture(
        s_num, alt_text, widths="[640, 1280]",
        sizes="(max-width: 940px) 100vw, 900px", loading="lazy", indent="      ",
    )
    out += '    </div>\n'
    out += '    <div class="split-text">\n'
    if label:
        out += f'      <div class="split-label">{esc(label)}</div>\n'
    if headline:
        out += f'      <h2 class="split-headline">{headline}</h2>\n'
    for p in paragraphs:
        out += f'      <p class="split-body">{p}</p>\n'
    out += '    </div>\n'
    out += '  </section>\n'
    return out


ASTRO_BUILDERS = {
    "text-only": lambda b, c: build_astro_text(b, c, ""),
    "dramatic": lambda b, c: build_astro_text(b, c, "dramatic"),
    "brief": lambda b, c: build_astro_text(b, c, "brief"),
    "slide": lambda b, c: build_astro_slide(b, c, cinematic=False),
    "cinematic": lambda b, c: build_astro_slide(b, c, cinematic=True),
    "slide-overlay": build_astro_slide_overlay,
    "crossfade": build_astro_crossfade,
    "triptych": build_astro_triptych,
    "split-side": build_astro_split_side,
    "stacked": build_astro_stacked,
    "break": build_html_break,
}


def assemble_astro(beats, design_system, resolver, page_title, page_description, layout_import, slides_import):
    """Assemble an Astro page importing { Picture } and ScrollytellingLayout."""
    ds = design_system or {}
    unique_slides = sorted({
        int(s) for beat in beats for s in beat.get("slides", []) if isinstance(s, int) or str(s).isdigit()
    })

    slides_base = slides_import.rstrip("/")
    frontmatter_lines = [
        "---",
        "import { Picture } from 'astro:assets';",
        f"import ScrollytellingLayout from '{layout_import}';",
        "",
    ]
    for num in unique_slides:
        fname = resolver.filename(num)
        frontmatter_lines.append(f"import {slide_var(num)} from '{slides_base}/{fname}';")
    frontmatter_lines.append("---")

    # Optional layout props from design-system
    layout_props = [
        f'  title="{esc(page_title)}"',
        f'  description="{esc(page_description)}"',
    ]
    back_href = ds.get("backHref")
    back_label = ds.get("backLabel")
    if isinstance(ds.get("header"), dict):
        back_href = ds["header"].get("backHref", back_href)
        back_label = ds["header"].get("backLabel", back_label)
    if back_href:
        layout_props.append(f'  backHref="{esc(back_href)}"')
    if back_label:
        layout_props.append(f'  backLabel="{esc(back_label)}"')

    css_vars = ds.get("css_vars", {}) or {}
    theme_entries = []
    theme_map = [
        ("--bg", "bg"),
        ("--bg-hero", "bgHero"),
        ("--accent", "accent"),
        ("--accent-light", "accentLight"),
    ]
    for css_key, prop_key in theme_map:
        if css_key in css_vars:
            theme_entries.append(f"{prop_key}: '{css_vars[css_key]}'")
    if theme_entries:
        layout_props.append("  theme={{ " + ", ".join(theme_entries) + " }}")

    ctx = {
        "index": 0,
        "has_h1": False,
        "overlay_count": 0,
        "resolver": resolver,
        "title": page_title,
    }

    beat_blocks = []
    for i, beat in enumerate(beats):
        ctx["index"] = i
        if beat.get("status") == "proposed" and beat.get("type") != "break":
            label = strip_html(beat.get("headline") or beat.get("type") or f"beat {i}")
            print(f"Warning: Beat '{label}' is still 'proposed', not 'confirmed'.", file=sys.stderr)
        beat_type = beat.get("type", "")
        builder = ASTRO_BUILDERS.get(beat_type)
        if not builder:
            print(f"Warning: Unknown beat type '{beat_type}', skipping.", file=sys.stderr)
            beat_blocks.append(f"  {{/* Unknown beat type: {esc(beat_type)} */}}\n")
        else:
            beat_blocks.append(builder(beat, ctx))

    return (
        "\n".join(frontmatter_lines)
        + "\n\n<ScrollytellingLayout\n"
        + "\n".join(layout_props)
        + "\n>\n"
        + "\n".join(beat_blocks)
        + "</ScrollytellingLayout>\n"
    )


# ── Validation ──

def validate_storyboard(beats, design_system, ds_error, resolver, base_dir=None):
    """Validate BEATS array and optional design-system JSON. Returns list of error/warning strings."""
    issues = []

    if ds_error:
        issues.append(f"ERROR: Invalid JSON in #design-system: {ds_error}")
    elif isinstance(design_system, dict):
        mode = design_system.get("mode")
        if mode is not None and mode not in ("dark", "light"):
            issues.append(f"ERROR: design-system.mode must be 'dark' or 'light', got '{mode}'")
        frame_style = design_system.get("frameStyle")
        if frame_style is not None and frame_style not in ("elevated", "hairline", "flat"):
            issues.append(f"ERROR: design-system.frameStyle must be 'elevated', 'hairline', or 'flat', got '{frame_style}'")

    if not isinstance(beats, list) or len(beats) == 0:
        issues.append("ERROR: BEATS array is empty")
        return issues

    for i, beat in enumerate(beats):
        beat_id = strip_html(beat.get("headline") or beat.get("type") or f"beat {i}")
        beat_type = beat.get("type", "")

        if not beat_type:
            issues.append(f"ERROR: Beat {i} ({beat_id}) has no 'type' field")
        elif beat_type not in VALID_BEAT_TYPES:
            issues.append(f"ERROR: Beat {i} ({beat_id}) has unknown type '{beat_type}'")

        if not beat.get("section") and beat_type != "break":
            issues.append(f"WARNING: Beat {i} ({beat_id}) has no 'section' field")

        if beat_type in IMAGE_BEAT_TYPES:
            slides = beat.get("slides", [])
            if not slides:
                issues.append(f"ERROR: Beat {i} ({beat_id}) type '{beat_type}' requires slides but has none")
            elif beat_type == "crossfade" and len(slides) < 2:
                issues.append(f"ERROR: Beat {i} ({beat_id}) type 'crossfade' needs 2 slides, has {len(slides)}")
            elif beat_type == "triptych" and len(slides) < 3:
                issues.append(f"WARNING: Beat {i} ({beat_id}) type 'triptych' expects 3 slides, has {len(slides)}")

            if base_dir and slides:
                for s in slides:
                    rel = resolver.path(s)
                    img_path = os.path.join(base_dir, rel)
                    if not os.path.isfile(img_path):
                        issues.append(f"ERROR: Beat {i} ({beat_id}) references slide {s} but {rel} not found")

            alt = beat.get("alt")
            if not alt or (isinstance(alt, list) and not any(str(a).strip() for a in alt)):
                issues.append(f"WARNING: Beat {i} ({beat_id}) has no alt text")
            elif beat_type == "crossfade" and isinstance(alt, list) and len(alt) < 2:
                issues.append(f"WARNING: Beat {i} ({beat_id}) crossfade alt array has fewer than 2 entries")
            elif beat_type == "triptych" and isinstance(alt, list) and len(alt) < 3:
                issues.append(f"WARNING: Beat {i} ({beat_id}) triptych alt array has fewer than 3 entries")

        if beat_type == "slide-overlay" and not beat.get("headline") and not beat.get("body"):
            issues.append(f"WARNING: Beat {i} ({beat_id}) type 'slide-overlay' has no headline or body commentary")

        status = beat.get("status", "")
        if status == "proposed" and beat_type != "break":
            issues.append(f"WARNING: Beat {i} ({beat_id}) is still 'proposed'")

    for i in range(2, len(beats)):
        t0 = beats[i - 2].get("type", "")
        t1 = beats[i - 1].get("type", "")
        t2 = beats[i].get("type", "")
        if t0 == t1 == t2 and t0 not in ("text-only", "break"):
            issues.append(f"WARNING: 3 consecutive '{t0}' beats at positions {i - 2}-{i}")

    return issues


# ── CLI ──

def main():
    parser = argparse.ArgumentParser(
        description="Build standalone scrollytelling HTML or an Astro page from a storyboard."
    )
    parser.add_argument("storyboard", help="Path to storyboard HTML file")
    parser.add_argument("--output", "-o", default=None, help="Output file path")
    parser.add_argument(
        "--format", choices=["html", "astro"], default="html",
        help="Output format: standalone html (default) or astro page",
    )
    parser.add_argument("--scaffold", default=None, help="Path to custom HTML scaffold (escape hatch)")
    parser.add_argument("--validate", action="store_true", help="Validate storyboard without building")
    parser.add_argument("--title", default=None, help="Override page title")
    parser.add_argument("--description", default=None, help="Override meta description")
    parser.add_argument("--slide-ext", default=None, help="Override slide image extension (e.g. png, jpg)")
    parser.add_argument(
        "--layout-import", default="../../layouts/ScrollytellingLayout.astro",
        help="Astro mode: import path for ScrollytellingLayout",
    )
    parser.add_argument(
        "--slides-import", default="../../assets/slides",
        help="Astro mode: base import path for slide image assets",
    )
    args = parser.parse_args()

    if not os.path.isfile(args.storyboard):
        print(f"Error: Storyboard not found: {args.storyboard}", file=sys.stderr)
        sys.exit(1)

    storyboard_html = read_storyboard_html(args.storyboard)
    storyboard_dir = os.path.dirname(os.path.abspath(args.storyboard))

    beats, _ = extract_json_script(storyboard_html, "beats-data", required=True)
    design_system, ds_error = extract_json_script(storyboard_html, "design-system", required=False)

    print(f"Found {len(beats)} beats in storyboard.", file=sys.stderr)

    ds = design_system if isinstance(design_system, dict) else {}
    effective_ext = args.slide_ext or ds.get("slide_ext")
    resolver = SlideResolver(base_dir=storyboard_dir, slide_ext=effective_ext)

    if args.validate:
        issues = validate_storyboard(beats, design_system, ds_error, resolver, base_dir=storyboard_dir)
        if issues:
            for issue in issues:
                print(issue, file=sys.stderr)
            errors = [x for x in issues if x.startswith("ERROR")]
            warnings = [x for x in issues if x.startswith("WARNING")]
            print(f"\nValidation: {len(errors)} error(s), {len(warnings)} warning(s)", file=sys.stderr)
            sys.exit(1 if errors else 0)
        print("Validation passed: no issues found.", file=sys.stderr)
        sys.exit(0)

    if ds_error:
        print(f"Warning: Found #design-system block but JSON is invalid ({ds_error}). Using defaults.", file=sys.stderr)

    page_title = (
        args.title
        or ds.get("title")
        or extract_storyboard_title(storyboard_html)
        or "Scrollytelling Essay"
    )
    page_description = (
        args.description
        or ds.get("description")
        or "An interactive scrollytelling essay adapted from presentation slides."
    )

    confirmed = sum(1 for b in beats if b.get("status") == "confirmed")
    proposed = sum(1 for b in beats if b.get("status") == "proposed" and b.get("type") != "break")
    if proposed > 0:
        print(f"Warning: {proposed} beats are still 'proposed'. Consider confirming all beats before building.", file=sys.stderr)

    if args.format == "astro":
        output_path = args.output or os.path.join(storyboard_dir, "scrollytelling.astro")
        result = assemble_astro(
            beats,
            ds,
            resolver,
            page_title,
            page_description,
            layout_import=args.layout_import,
            slides_import=args.slides_import,
        )
    else:
        output_path = args.output or os.path.join(storyboard_dir, "scrollytelling.html")
        scaffold_path = args.scaffold if args.scaffold else DEFAULT_SCAFFOLD
        if not args.scaffold and ds:
            print(f"Applying design system from storyboard (mode={ds.get('mode', 'dark')}, frame={ds.get('frameStyle', 'elevated')}).", file=sys.stderr)
        result = assemble_html(
            beats,
            scaffold_path,
            ds,
            resolver,
            page_title,
            page_description,
            use_design_system=not bool(args.scaffold),
        )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(result)

    print(f"Built {output_path} ({args.format}, {len(beats)} beats, {confirmed} confirmed)", file=sys.stderr)


if __name__ == "__main__":
    main()
