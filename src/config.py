"""Central configuration for the engraving pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent

# --- Paths ---
STEP_FILE = PROJECT_ROOT / "assets/models/Box_5_loch.stp"
STL_FILE = PROJECT_ROOT / "assets/models/Box_5_loch.stl"
NAMES_FILE = PROJECT_ROOT / "data/names.txt"
FONT_NAME = "Antique Olive Std:style=Bold"  # fontconfig name for OpenSCAD
OUTPUT_DIR = PROJECT_ROOT / "output"
MANIFEST_FILENAME = "print_manifest.md"

# --- Tool paths ---
CONVERT_SCRIPT = PROJECT_ROOT / "scripts/convert_step_to_stl.py"
SCAD_FILE = PROJECT_ROOT / "templates/engrave_name.scad"
OPENSCAD_BIN = "openscad"
FREECADCMD_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"

# --- Engraving parameters ---
ENGRAVE_DEPTH = 0.1  # mm
FONT_SIZE_MAX = 8  # mm - max font size
FONT_SIZE_MIN = 3  # mm - min font size
MODEL_WIDTH_USAGE = 0.80  # use max 80% of model width for text
