"""Central configuration for the engraving pipeline."""

from pathlib import Path

# --- Paths ---
PROJECT_ROOT = Path(__file__).parent.parent
STEP_FILE = PROJECT_ROOT / "assets" / "models" / "Box_5_loch.stp"
STL_FILE = PROJECT_ROOT / "assets" / "models" / "Box_5_loch.stl"
NAMES_FILE = PROJECT_ROOT / "data" / "names.txt"
FONT_FILE = PROJECT_ROOT / "assets" / "fonts" / "Antique-Olive-Std-Bold_3863.ttf"
FONT_NAME = "Antique Olive Std:style=Bold"  # fontconfig name for OpenSCAD
SCAD_FILE = PROJECT_ROOT / "templates" / "engrave_name.scad"
CONVERT_SCRIPT = PROJECT_ROOT / "scripts" / "convert_step_to_stl.py"
OUTPUT_DIR = PROJECT_ROOT / "output_stl"

# --- Tool paths ---
OPENSCAD_BIN = "openscad"
FREECADCMD_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd"

# --- Engraving parameters ---
ENGRAVE_DEPTH = 0.1  # mm
FONT_SIZE_MAX = 8  # mm - max font size
FONT_SIZE_MIN = 3  # mm - min font size
MODEL_WIDTH_USAGE = 0.80  # use max 80% of model width for text
