#!/usr/bin/env python3
"""Lean regression tests for scrollytelling-generator's deterministic scripts.

Focused strictly on contract boundaries and silent-data-corruption traps in
scripts/build.py and scripts/extract.py (stdlib only, zero external deps).
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
BUILD_PY = os.path.join(SCRIPTS_DIR, "build.py")
EXTRACT_PY = os.path.join(SCRIPTS_DIR, "extract.py")
SCAFFOLD_HTML = os.path.join(REPO_ROOT, "templates", "base-scaffold.html")

sys.path.insert(0, SCRIPTS_DIR)
import build as build_mod  # noqa: E402
import extract as extract_mod  # noqa: E402


def write_storyboard(directory, beats, design_system=None):
    ds_tag = (
        f'<script type="application/json" id="design-system">\n{json.dumps(design_system)}\n</script>\n'
        if design_system is not None
        else ""
    )
    path = os.path.join(directory, "storyboard.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(
            "<!DOCTYPE html><html><head><title>Storyboard — Test</title></head><body>\n"
            f"{ds_tag}"
            f'<script type="application/json" id="beats-data">\n{json.dumps(beats)}\n</script>\n'
            "</body></html>\n"
        )
    return path


class TestBuildScript(unittest.TestCase):
    def test_end_to_end_validate_and_build_with_arbitrary_slide_names(self):
        """Natural-sorted arbitrary filenames in slides/ work without extract.py."""
        with tempfile.TemporaryDirectory() as tmp:
            slides_dir = os.path.join(tmp, "slides")
            os.makedirs(slides_dir)
            for name in ("Deck_1.png", "Deck_2.jpg", "Deck_10.webp"):
                with open(os.path.join(slides_dir, name), "wb") as f:
                    f.write(b"stub")

            beats = [
                {"section": "Intro", "sn": "i", "type": "split-side", "slides": [1], "status": "confirmed",
                 "headline": "Opening with regex \\1 safe title", "body": "Body line", "alt": "First slide"},
                {"section": "Compare", "sn": "ii", "type": "crossfade", "slides": [2, 3], "status": "confirmed",
                 "headline": "", "body": "Caption 1: Before\nCaption 2: After", "alt": ["Before", "After"]},
            ]
            ds = {
                "title": r"Slash \1 Safe Essay",
                "description": r"Handles \2 and $100 safely",
                "mode": "light",
                "frameStyle": "hairline",
                "css_vars": {"--accent": "#1d4ed8"},
            }
            sb = write_storyboard(tmp, beats, ds)

            val = subprocess.run([sys.executable, BUILD_PY, sb, "--validate"], capture_output=True, text=True)
            self.assertEqual(val.returncode, 0, val.stderr)

            out_html = os.path.join(tmp, "out.html")
            built = subprocess.run([sys.executable, BUILD_PY, sb, "--output", out_html], capture_output=True, text=True)
            self.assertEqual(built.returncode, 0, built.stderr)

            with open(out_html, encoding="utf-8") as f:
                html = f.read()
            self.assertIn('data-theme="light"', html)
            self.assertIn('data-frame="hairline"', html)
            self.assertIn('src="slides/Deck_1.png"', html)
            self.assertIn('src="slides/Deck_2.jpg"', html)
            self.assertIn('src="slides/Deck_10.webp"', html)
            # Single <h1> guaranteed even when Beat 0 is split-side
            self.assertEqual(html.count("<h1"), 1)
            # No empty <nav> landmark when backHref is omitted
            self.assertNotIn("<nav ", html)

    def test_custom_scaffold_still_applies_design_system(self):
        """Passing --scaffold must still inject #design-system tokens and mode."""
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "slides"))
            custom_scaffold = os.path.join(tmp, "custom.html")
            with open(SCAFFOLD_HTML, encoding="utf-8") as src, open(custom_scaffold, "w", encoding="utf-8") as dst:
                dst.write(src.read())

            beats = [
                {"section": "Intro", "sn": "i", "type": "text-only", "slides": [], "status": "confirmed",
                 "headline": "Hello", "body": "World", "alt": ""}
            ]
            ds = {"title": "Custom Light", "mode": "light", "css_vars": {"--accent": "#9e4324"}}
            sb = write_storyboard(tmp, beats, ds)
            out_html = os.path.join(tmp, "out.html")

            res = subprocess.run(
                [sys.executable, BUILD_PY, sb, "--scaffold", custom_scaffold, "--output", out_html],
                capture_output=True, text=True,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(out_html, encoding="utf-8") as f:
                html = f.read()
            self.assertIn('data-theme="light"', html)
            self.assertIn("--accent: #9e4324;", html)

    def test_malformed_agent_json_fails_cleanly_without_traceback(self):
        """Non-list #beats-data and string slide IDs fail with readable errors, never tracebacks."""
        with tempfile.TemporaryDirectory() as tmp:
            sb_null = write_storyboard(tmp, None)
            res = subprocess.run([sys.executable, BUILD_PY, sb_null, "--validate"], capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertNotIn("Traceback", res.stderr)
            self.assertIn("ERROR:", res.stderr)

            sb_bad_slide = write_storyboard(tmp, [
                {"section": "Intro", "sn": "i", "type": "slide", "slides": ["1"], "status": "confirmed",
                 "headline": "", "body": "", "alt": "Slide 1"}
            ])
            res2 = subprocess.run([sys.executable, BUILD_PY, sb_bad_slide, "--validate"], capture_output=True, text=True)
            self.assertNotEqual(res2.returncode, 0)
            self.assertNotIn("Traceback", res2.stderr)
            self.assertIn("non-integer slide reference", res2.stderr)

    def test_nested_output_paths_and_bold_multiline_captions(self):
        """Nested --output auto-creates dirs, rewrites relative slide paths, and parses **Caption N:**."""
        with tempfile.TemporaryDirectory() as tmp:
            slides_dir = os.path.join(tmp, "slides")
            os.makedirs(slides_dir)
            for i in (1, 2):
                with open(os.path.join(slides_dir, f"slide-00{i}.png"), "wb") as f:
                    f.write(b"stub")

            beats = [
                {"section": "Compare", "sn": "i", "type": "crossfade", "slides": [1, 2], "status": "confirmed",
                 "headline": "", "alt": ["Before", "After"],
                 "body": "**Caption 1:** First line\ncontinued thought.\n**Caption 2:** Second view."}
            ]
            sb = write_storyboard(tmp, beats, {"title": "Nested"})
            nested_out = os.path.join(tmp, "dist", "essay.html")
            res = subprocess.run([sys.executable, BUILD_PY, sb, "--output", nested_out], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            with open(nested_out, encoding="utf-8") as f:
                html = f.read()
            self.assertIn('src="../slides/slide-001.png"', html)
            self.assertIn("First line continued thought.", html)
            self.assertIn("Second view.", html)

            # Unparsed crossfade body emits a validation warning
            sb_warn = write_storyboard(tmp, [
                {"section": "Compare", "sn": "i", "type": "crossfade", "slides": [1, 2], "status": "confirmed",
                 "headline": "", "alt": ["A", "B"], "body": "Only one unlabelled paragraph."}
            ])
            val = subprocess.run([sys.executable, BUILD_PY, sb_warn, "--validate"], capture_output=True, text=True)
            self.assertEqual(val.returncode, 0)
            self.assertIn("Caption 1:", val.stderr)


class TestExtractScript(unittest.TestCase):
    def test_markdown_notes_preserve_empty_slides_and_strip_frontmatter(self):
        """Horizontal-rule notes must not shift indices when a slide has blank notes or YAML frontmatter."""
        with tempfile.TemporaryDirectory() as tmp:
            notes_path = os.path.join(tmp, "notes.md")
            with open(notes_path, "w", encoding="utf-8") as f:
                f.write("---\ntitle: Talk\n---\nSlide one notes.\n---\n\n---\nSlide three notes.\n")

            parsed = extract_mod.parse_markdown_notes(notes_path)
            self.assertEqual(parsed[1][1], "Slide one notes.")
            self.assertNotIn(2, parsed)
            self.assertEqual(parsed[3][1], "Slide three notes.")

    def test_pptx_hidden_slide_detection(self):
        """Hidden slides (show='0') are skipped so metadata aligns with LibreOffice PDF output."""
        class FakeElem:
            def __init__(self, show=None):
                self._show = show
            def get(self, key, default=None):
                return self._show if self._show is not None else default

        class FakeSlide:
            def __init__(self, show=None):
                self._element = FakeElem(show)

        self.assertFalse(extract_mod.is_slide_hidden(FakeSlide(None)))
        self.assertFalse(extract_mod.is_slide_hidden(FakeSlide("1")))
        self.assertTrue(extract_mod.is_slide_hidden(FakeSlide("0")))
        self.assertTrue(extract_mod.is_slide_hidden(FakeSlide("false")))

    def test_image_folder_mode_natural_sort(self):
        """Image-folder extraction sorts slide-2 before slide-10 with zero external dependencies."""
        with tempfile.TemporaryDirectory() as tmp:
            src_dir = os.path.join(tmp, "raw")
            out_dir = os.path.join(tmp, "proj")
            os.makedirs(src_dir)
            for name in ("slide-10.png", "slide-2.png", "slide-1.png"):
                with open(os.path.join(src_dir, name), "wb") as f:
                    f.write(name.encode("utf-8"))

            res = subprocess.run([sys.executable, EXTRACT_PY, src_dir, "--output-dir", out_dir], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            for out_name, expected in (
                ("slide-001.png", b"slide-1.png"),
                ("slide-002.png", b"slide-2.png"),
                ("slide-003.png", b"slide-10.png"),
            ):
                with open(os.path.join(out_dir, "slides", out_name), "rb") as f:
                    self.assertEqual(f.read(), expected)

            # Re-exporting a shorter deck removes stale slide-003.png
            os.remove(os.path.join(src_dir, "slide-10.png"))
            res2 = subprocess.run([sys.executable, EXTRACT_PY, src_dir, "--output-dir", out_dir], capture_output=True, text=True)
            self.assertEqual(res2.returncode, 0, res2.stderr)
            self.assertFalse(os.path.exists(os.path.join(out_dir, "slides", "slide-003.png")))

    def test_pptx_recursive_group_and_table_extraction(self):
        """collect_pptx_shapes recurses into grouped shapes and tables."""
        class FakeTextFrame:
            def __init__(self, text):
                self.text = text

        class FakeShape:
            def __init__(self, text="", shape_type=1, sub_shapes=None, rows=None):
                self.shape_type = shape_type
                self.has_text_frame = bool(text)
                self.text_frame = FakeTextFrame(text) if text else None
                self.shapes = sub_shapes
                self.has_table = rows is not None
                if rows is not None:
                    self.table = type("T", (), {
                        "rows": [type("R", (), {"cells": [type("C", (), {"text": c})() for c in r]})() for r in rows]
                    })()

        shapes = [
            FakeShape(text="Slide Title"),
            FakeShape(shape_type=6, sub_shapes=[FakeShape(text="Grouped callout"), FakeShape(shape_type=13)]),
            FakeShape(rows=[["Col A", "Col B"], ["1", "2"]]),
        ]
        title, text_content, has_images = extract_mod.collect_pptx_shapes(shapes)
        self.assertEqual(title, "Slide Title")
        self.assertEqual(text_content, ["Grouped callout", "Col A | Col B\n1 | 2"])
        self.assertTrue(has_images)


if __name__ == "__main__":
    unittest.main()
