#!/usr/bin/env python3
"""
Extract slides and metadata for scrollytelling-generator.

Auto-detects three input modes from the source path:
  1. Image folder  — Python stdlib ONLY (zero external dependencies)
  2. PDF deck      — Requires only pdftoppm (poppler); uses pdftotext if available
  3. PPTX deck     — Requires python-pptx, LibreOffice, and pdftoppm

Usage:
    python3 extract.py slides/ [--notes notes.md] [--output-dir .]
    python3 extract.py deck.pdf [--format png|jpg] [--dpi 150] [--notes notes.md] [--output-dir .]
    python3 extract.py deck.pptx [--format png|jpg] [--dpi 150] [--notes notes.md] [--output-dir .]

Output:
    slides/slide-001.<ext>, slide-002.<ext>, ...   (one per slide)
    slides-data.json                                (structured metadata)
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
MACOS_SOFFICE = "/Applications/LibreOffice.app/Contents/MacOS/soffice"


def natural_sort_key(text):
    """Sort strings with embedded numbers in human order (slide-2 before slide-10)."""
    return [int(tok) if tok.isdigit() else tok.lower() for tok in re.split(r"(\d+)", text)]


def find_soffice():
    """Locate LibreOffice headless binary on PATH or macOS default install."""
    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if binary:
        return binary
    if os.path.isfile(MACOS_SOFFICE) and os.access(MACOS_SOFFICE, os.X_OK):
        return MACOS_SOFFICE
    return None


def parse_markdown_notes(notes_path):
    """Parse optional Markdown presenter notes into {slide_num: (title, notes)}.

    Supports two formats:
      1. Numbered headings: '## Slide 1' or '## Slide 1: Opening title'
      2. Horizontal rules: blocks separated by '---' mapped sequentially 1..N
    """
    with open(notes_path, "r", encoding="utf-8") as f:
        content = f.read()

    heading_re = re.compile(r"^#{1,3}\s+Slide\s+(\d+)(?:\s*[:\-—]\s*(.*))?$", re.IGNORECASE)
    lines = content.splitlines()

    by_slide = {}
    current_num = None
    current_title = ""
    current_lines = []
    found_headings = False

    def flush():
        if current_num is not None:
            note_text = "\n".join(current_lines).strip()
            by_slide[current_num] = (current_title.strip(), note_text)

    for line in lines:
        match = heading_re.match(line.strip())
        if match:
            found_headings = True
            flush()
            current_num = int(match.group(1))
            current_title = (match.group(2) or "").strip()
            current_lines = []
        elif current_num is not None:
            current_lines.append(line)

    if found_headings:
        flush()
        return by_slide

    # Fallback: strip optional leading YAML frontmatter, then split on '---' preserving empty slides
    stripped = re.sub(r"\A---\s*\n.*?\n---\s*(?:\n|\Z)", "", content, count=1, flags=re.DOTALL)
    raw_blocks = re.split(r"(?m)^\s*---\s*$", stripped)
    # Ignore a single empty trailing block caused by a final '---' line
    if len(raw_blocks) > 1 and not raw_blocks[-1].strip():
        raw_blocks.pop()
    for idx, block in enumerate(raw_blocks, 1):
        cleaned = block.strip()
        if cleaned:
            by_slide[idx] = ("", cleaned)
    return by_slide


def merge_notes(slides, notes_map):
    """Attach parsed Markdown notes to slide entries."""
    if not notes_map:
        return
    for slide in slides:
        num = slide["number"]
        if num in notes_map:
            note_title, note_body = notes_map[num]
            if note_title and not slide.get("title"):
                slide["title"] = note_title
            if note_body:
                existing = slide.get("speaker_notes", "").strip()
                slide["speaker_notes"] = f"{existing}\n\n{note_body}".strip() if existing else note_body


def check_pdf_dependencies():
    """Verify PDF-to-image converter is available (pdftoppm or pdf2image)."""
    if shutil.which("pdftoppm"):
        return
    try:
        import pdf2image  # noqa: F401
        return
    except ImportError:
        pass
    print(
        "Missing dependency for PDF extraction:\n"
        "  Install poppler (recommended, provides pdftoppm and pdftotext):\n"
        "    macOS:  brew install poppler\n"
        "    Linux:  sudo apt install poppler-utils\n"
        "  Or install pdf2image: pip install pdf2image\n",
        file=sys.stderr,
    )
    sys.exit(1)


def check_pptx_dependencies():
    """Verify dependencies required for direct .pptx extraction."""
    errors = []

    try:
        from pptx import Presentation  # noqa: F401
    except ImportError:
        errors.append(
            "python-pptx is not installed.\n"
            "  Run ./setup.sh or: pip install python-pptx"
        )

    if not find_soffice():
        errors.append(
            "LibreOffice is not installed (needed to render .pptx slides as images).\n"
            "  macOS:  brew install --cask libreoffice\n"
            "  Linux:  sudo apt install libreoffice\n"
            "  Tip: You can skip LibreOffice by exporting slides as PNG/JPG/PDF from\n"
            "       Keynote, PowerPoint, Google Slides, or Figma."
        )

    if not shutil.which("pdftoppm"):
        try:
            import pdf2image  # noqa: F401
        except ImportError:
            errors.append(
                "pdftoppm (poppler) is not installed (needed for multi-slide rendering).\n"
                "  macOS:  brew install poppler\n"
                "  Linux:  sudo apt install poppler-utils"
            )

    if errors:
        print("Missing dependencies for PPTX extraction:\n", file=sys.stderr)
        for err in errors:
            print(f"  {err}\n", file=sys.stderr)
        sys.exit(1)


def clean_stale_slides(slides_dir):
    """Remove previously exported slide-NNN.<ext> files so shorter re-exports don't leave phantoms."""
    if not os.path.isdir(slides_dir):
        return
    stale_re = re.compile(r"^slide-\d{3,}\.(png|jpg|jpeg|webp)$", re.IGNORECASE)
    for fname in os.listdir(slides_dir):
        if stale_re.match(fname):
            try:
                os.remove(os.path.join(slides_dir, fname))
            except OSError:
                pass


def pdf_to_images(pdf_path, slides_dir, img_format="png", dpi=150):
    """Convert PDF pages to individual PNG or JPG files."""
    os.makedirs(slides_dir, exist_ok=True)
    clean_stale_slides(slides_dir)
    ext = "jpg" if img_format == "jpg" else "png"

    if shutil.which("pdftoppm"):
        fmt_flag = "-jpeg" if ext == "jpg" else "-png"
        with tempfile.TemporaryDirectory() as img_tmp:
            prefix = os.path.join(img_tmp, "slide")
            result = subprocess.run(
                ["pdftoppm", fmt_flag, "-r", str(dpi), pdf_path, prefix],
                capture_output=True,
                text=True,
            )
            if result.returncode != 0:
                print(f"pdftoppm failed:\n{result.stderr}", file=sys.stderr)
                sys.exit(1)
            exported = sorted(
                (f for f in os.listdir(img_tmp) if f.lower().endswith(f".{ext}")),
                key=natural_sort_key,
            )
            if not exported:
                print(f"Error: PDF export produced 0 slide images from {pdf_path}.", file=sys.stderr)
                sys.exit(1)
            image_paths = []
            for i, fname in enumerate(exported, 1):
                dst_name = f"slide-{i:03d}.{ext}"
                shutil.copy2(
                    os.path.join(img_tmp, fname),
                    os.path.join(slides_dir, dst_name),
                )
                image_paths.append(f"slides/{dst_name}")
            return image_paths

    # Fallback: pdf2image
    try:
        from pdf2image import convert_from_path

        pil_fmt = "JPEG" if ext == "jpg" else "PNG"
        images = convert_from_path(pdf_path, dpi=dpi, fmt=pil_fmt.lower())
        if not images:
            print(f"Error: PDF export produced 0 slide images from {pdf_path}.", file=sys.stderr)
            sys.exit(1)
        image_paths = []
        for i, img in enumerate(images, 1):
            dst_name = f"slide-{i:03d}.{ext}"
            img.save(os.path.join(slides_dir, dst_name), pil_fmt)
            image_paths.append(f"slides/{dst_name}")
        return image_paths
    except ImportError:
        check_pdf_dependencies()
        return []


def extract_pdf_text(pdf_path):
    """Extract per-page text using pdftotext if available. Returns list of (title, text_content)."""
    if not shutil.which("pdftotext"):
        return []

    result = subprocess.run(
        ["pdftotext", pdf_path, "-"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []

    raw_pages = result.stdout.split("\f")
    # pdftotext emits a trailing empty page after the final form feed
    if raw_pages and not raw_pages[-1].strip():
        raw_pages.pop()

    pages = []
    for page_text in raw_pages:
        lines = [ln.strip() for ln in page_text.splitlines() if ln.strip()]
        if lines:
            pages.append((lines[0], lines[1:]))
        else:
            pages.append(("", []))
    return pages


def extract_from_image_folder(source_dir, output_dir, notes_map):
    """Mode 1: Index an existing folder of slide images (Python stdlib only)."""
    slides_dir = os.path.join(output_dir, "slides")
    src_abs = os.path.abspath(source_dir)
    dst_abs = os.path.abspath(slides_dir)

    candidates = sorted(
        (
            f
            for f in os.listdir(src_abs)
            if os.path.isfile(os.path.join(src_abs, f))
            and os.path.splitext(f)[1].lower() in IMAGE_EXTENSIONS
        ),
        key=natural_sort_key,
    )

    if not candidates:
        print(
            f"Error: No slide images ({', '.join(IMAGE_EXTENSIONS)}) found in {source_dir}",
            file=sys.stderr,
        )
        sys.exit(1)

    in_place = os.path.realpath(src_abs) == os.path.realpath(dst_abs)
    if not in_place:
        os.makedirs(dst_abs, exist_ok=True)
        clean_stale_slides(dst_abs)

    slides = []
    exts = set()
    for i, fname in enumerate(candidates, 1):
        ext = os.path.splitext(fname)[1].lower().lstrip(".")
        exts.add(ext)
        if in_place:
            rel_image = f"slides/{fname}"
        else:
            dst_name = f"slide-{i:03d}.{ext}"
            shutil.copy2(os.path.join(src_abs, fname), os.path.join(dst_abs, dst_name))
            rel_image = f"slides/{dst_name}"

        slides.append({
            "number": i,
            "image": rel_image,
            "title": "",
            "text_content": [],
            "speaker_notes": "",
        })

    merge_notes(slides, notes_map)
    image_format = next(iter(exts)) if len(exts) == 1 else "mixed"

    return {
        "slides": slides,
        "metadata": {
            "slide_count": len(slides),
            "source_mode": "images",
            "image_format": image_format,
            "has_speaker_notes": any(s.get("speaker_notes") for s in slides),
        },
    }


def extract_from_pdf(pdf_path, output_dir, img_format, dpi, notes_map):
    """Mode 2: Export pages from a PDF deck using pdftoppm (+ optional pdftotext)."""
    check_pdf_dependencies()
    slides_dir = os.path.join(output_dir, "slides")

    print(f"Rendering PDF pages ({img_format}, {dpi} DPI) to {slides_dir}/...", file=sys.stderr)
    image_paths = pdf_to_images(pdf_path, slides_dir, img_format=img_format, dpi=dpi)
    print(f"Exported {len(image_paths)} slide images.", file=sys.stderr)

    pdf_pages = extract_pdf_text(pdf_path)
    if pdf_pages:
        print("Extracted text via pdftotext.", file=sys.stderr)

    slides = []
    for i, rel_image in enumerate(image_paths, 1):
        title, text_content = pdf_pages[i - 1] if i - 1 < len(pdf_pages) else ("", [])
        slides.append({
            "number": i,
            "image": rel_image,
            "title": title,
            "text_content": text_content,
            "speaker_notes": "",
        })

    merge_notes(slides, notes_map)

    return {
        "slides": slides,
        "metadata": {
            "slide_count": len(slides),
            "source_mode": "pdf",
            "image_format": img_format,
            "has_speaker_notes": any(s.get("speaker_notes") for s in slides),
        },
    }


def is_slide_hidden(slide):
    """Return True if a python-pptx slide is marked hidden (show="0"), which LibreOffice skips."""
    element = getattr(slide, "_element", None)
    if element is None:
        return False
    return str(element.get("show", "1")).lower() in ("0", "false")


def collect_pptx_shapes(shapes):
    """Recursively extract (title, text_content, has_images) across shapes, groups, and tables."""
    title = ""
    text_content = []
    has_images = False

    def visit(shape_iter):
        nonlocal title, has_images
        for shape in shape_iter:
            if getattr(shape, "shape_type", None) == 13:  # MSO_SHAPE_TYPE.PICTURE
                has_images = True

            # Recurse into grouped shapes (MSO_SHAPE_TYPE.GROUP == 6)
            sub_shapes = getattr(shape, "shapes", None)
            if sub_shapes is not None and getattr(shape, "shape_type", None) == 6:
                visit(sub_shapes)
                continue

            if getattr(shape, "has_table", False):
                rows_text = []
                for row in shape.table.rows:
                    cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                    if cells:
                        rows_text.append(" | ".join(cells))
                if rows_text:
                    text_content.append("\n".join(rows_text))
                continue

            if getattr(shape, "has_text_frame", False):
                text = shape.text_frame.text.strip()
                if not text:
                    continue
                if not title and (getattr(shape, "shape_type", None) == 14 or getattr(shape, "is_placeholder", False)):
                    try:
                        pf = shape.placeholder_format
                        if pf is not None and pf.idx == 0:
                            title = text
                            continue
                    except (ValueError, AttributeError):
                        pass
                text_content.append(text)

    visit(shapes)
    if not title and text_content:
        title = text_content.pop(0)
    return title, text_content, has_images


def extract_pptx_metadata(pptx_path, img_ext):
    """Extract text content, speaker notes, and layout info from each visible PPTX slide."""
    from pptx import Presentation

    prs = Presentation(pptx_path)
    slides = []
    visible_index = 0

    for slide in prs.slides:
        if is_slide_hidden(slide):
            continue
        visible_index += 1
        i = visible_index
        title, text_content, has_images = collect_pptx_shapes(slide.shapes)

        speaker_notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            speaker_notes = slide.notes_slide.notes_text_frame.text.strip()

        layout_name = slide.slide_layout.name if slide.slide_layout else ""

        slides.append({
            "number": i,
            "image": f"slides/slide-{i:03d}.{img_ext}",
            "title": title,
            "text_content": text_content,
            "speaker_notes": speaker_notes,
            "has_images": has_images,
            "layout_name": layout_name,
        })

    return {
        "slides": slides,
        "metadata": {
            "slide_count": len(slides),
            "source_mode": "pptx",
            "image_format": img_ext,
            "dimensions": {
                "width": prs.slide_width,
                "height": prs.slide_height,
            },
            "has_speaker_notes": any(s["speaker_notes"] for s in slides),
        },
    }


def extract_from_pptx(pptx_path, output_dir, img_format, dpi, notes_map):
    """Mode 3: Render PPTX via LibreOffice -> PDF -> pdftoppm and extract python-pptx metadata."""
    check_pptx_dependencies()
    soffice = find_soffice()
    slides_dir = os.path.join(output_dir, "slides")
    ext = "jpg" if img_format == "jpg" else "png"

    print(f"Exporting PPTX slide images ({ext}, {dpi} DPI) to {slides_dir}/...", file=sys.stderr)
    with tempfile.TemporaryDirectory() as tmpdir:
        lo_profile = os.path.join(tmpdir, "lo-profile")
        result = subprocess.run(
            [
                soffice,
                f"-env:UserInstallation=file://{lo_profile}",
                "--headless",
                "--convert-to", "pdf",
                "--outdir", tmpdir,
                os.path.abspath(pptx_path),
            ],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"LibreOffice PDF export failed:\n{result.stderr}", file=sys.stderr)
            sys.exit(1)

        pdf_files = [f for f in os.listdir(tmpdir) if f.lower().endswith(".pdf")]
        if not pdf_files:
            print("Error: LibreOffice produced no PDF output.", file=sys.stderr)
            sys.exit(1)

        image_paths = pdf_to_images(
            os.path.join(tmpdir, pdf_files[0]),
            slides_dir,
            img_format=ext,
            dpi=dpi,
        )

    print(f"Exported {len(image_paths)} slide images.", file=sys.stderr)

    print("Extracting text and speaker notes...", file=sys.stderr)
    data = extract_pptx_metadata(pptx_path, ext)
    merge_notes(data["slides"], notes_map)
    data["metadata"]["has_speaker_notes"] = any(s.get("speaker_notes") for s in data["slides"])

    if len(image_paths) != data["metadata"]["slide_count"]:
        print(
            f"Warning: Image export produced {len(image_paths)} images but PPTX has "
            f"{data['metadata']['slide_count']} slides.",
            file=sys.stderr,
        )

    return data


def main():
    parser = argparse.ArgumentParser(
        description="Extract slides and metadata from an image folder, PDF deck, or PPTX presentation."
    )
    parser.add_argument(
        "source",
        help="Path to a folder of slide images, a .pdf deck, or a .pptx presentation",
    )
    parser.add_argument(
        "--output-dir", "-o", default=".",
        help="Output project directory (default: current directory)",
    )
    parser.add_argument(
        "--notes", default=None,
        help="Optional Markdown file containing slide speaker notes",
    )
    parser.add_argument(
        "--format", choices=["png", "jpg"], default="png",
        help="Output image format for PDF/PPTX rendering (default: png)",
    )
    parser.add_argument(
        "--dpi", type=int, default=150,
        help="Render resolution in DPI for PDF/PPTX export (default: 150)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.source):
        print(f"Error: Source not found: {args.source}", file=sys.stderr)
        sys.exit(1)

    notes_map = None
    if args.notes:
        if not os.path.isfile(args.notes):
            print(f"Error: Notes file not found: {args.notes}", file=sys.stderr)
            sys.exit(1)
        notes_map = parse_markdown_notes(args.notes)
        print(f"Loaded notes for {len(notes_map)} slide(s) from {args.notes}.", file=sys.stderr)

    output_dir = os.path.abspath(args.output_dir)
    os.makedirs(output_dir, exist_ok=True)
    json_path = os.path.join(output_dir, "slides-data.json")

    if os.path.isdir(args.source):
        data = extract_from_image_folder(args.source, output_dir, notes_map)
    elif args.source.lower().endswith(".pdf"):
        data = extract_from_pdf(args.source, output_dir, args.format, args.dpi, notes_map)
    elif args.source.lower().endswith(".pptx"):
        data = extract_from_pptx(args.source, output_dir, args.format, args.dpi, notes_map)
    else:
        print(
            f"Error: Unsupported source '{args.source}'.\n"
            "Expected a directory of slide images (.png/.jpg/.webp), a .pdf file, or a .pptx file.",
            file=sys.stderr,
        )
        sys.exit(1)

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(
        f"Wrote {json_path} ({data['metadata']['slide_count']} slides, mode={data['metadata']['source_mode']})",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
