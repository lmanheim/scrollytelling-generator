#!/usr/bin/env bash
# Optional setup script for scrollytelling-generator skill
# Run from the skill directory: ./setup.sh
#
# Note: Image-folder input and build.py use Python stdlib only (no setup needed).
# This script checks optional tools for PDF and PPTX extraction.

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/scripts/.venv"

echo "Setting up scrollytelling-generator..."
echo ""

# Check Python 3.8+ (required for extract.py and build.py)
if ! command -v python3 &>/dev/null; then
  echo "Error: Python 3.8+ is required. Install it and re-run."
  exit 1
fi

if ! python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 8) else 1)'; then
  PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
  echo "Error: Python 3.8+ is required (found Python $PY_VERSION)."
  exit 1
fi

PY_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "[ok] Python $PY_VERSION (sufficient for image folders + build.py)"

# Check poppler / pdftoppm (optional: needed for PDF decks and multi-slide PPTX export)
if command -v pdftoppm &>/dev/null; then
  echo "[ok] pdftoppm (poppler) found — PDF extraction ready"
else
  echo ""
  echo "[optional] pdftoppm (poppler) not found — needed for PDF decks and multi-slide PPTX export:"
  echo "  macOS:  brew install poppler"
  echo "  Linux:  sudo apt install poppler-utils"
fi

# Check LibreOffice (optional: only needed for direct .pptx extraction)
if command -v soffice &>/dev/null || command -v libreoffice &>/dev/null || [ -d "/Applications/LibreOffice.app" ]; then
  echo "[ok] LibreOffice found — direct .pptx rendering ready"
else
  echo ""
  echo "[optional] LibreOffice not found — only needed if converting .pptx directly with extract.py:"
  echo "  macOS:  brew install --cask libreoffice"
  echo "  Linux:  sudo apt install libreoffice"
  echo "  (You can skip LibreOffice by exporting slides as PNG/JPG/PDF from Keynote, PowerPoint, Google Slides, or Figma.)"
fi

# Optional venv with python-pptx (only needed for direct .pptx metadata extraction)
echo ""
if [ -d "$VENV_DIR" ]; then
  echo "[ok] Optional PPTX venv already exists at scripts/.venv/"
else
  echo "Creating optional PPTX venv at scripts/.venv/ (for python-pptx)..."
  if python3 -m venv "$VENV_DIR" && "$VENV_DIR/bin/pip" install --quiet python-pptx; then
    echo "[ok] Installed python-pptx in scripts/.venv/"
  else
    rm -rf "$VENV_DIR"
    echo "[warn] Could not install python-pptx (offline or missing pip)."
    echo "       Image-folder and PDF workflows still work without it."
  fi
fi

echo ""
echo "Setup complete. Install location: $SCRIPT_DIR"
