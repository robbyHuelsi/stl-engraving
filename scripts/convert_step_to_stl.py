"""Convert STEP file to STL using FreeCAD headless CLI.

Usage:
    /Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd scripts/convert_step_to_stl.py

Or called from engrave_batch.py automatically.
"""

import sys
from pathlib import Path

# FreeCAD modules are not on sys.path by default — add before importing
_FREECAD_LIB_PATHS = [
    "/Applications/FreeCAD.app/Contents/Resources/lib",
    "/Applications/FreeCAD.app/Contents/lib",
]
for _p in _FREECAD_LIB_PATHS:
    if Path(_p).is_dir() and _p not in sys.path:
        sys.path.insert(0, _p)

import FreeCAD  # noqa: E402, F401 - required side-effect import
import MeshPart  # noqa: E402
import Part  # noqa: E402


def get_project_root() -> Path:
    """Return the project root directory (parent of scripts/)."""
    return Path(__file__).resolve().parent.parent


def convert(step_path: str, stl_path: str) -> None:
    """Convert a STEP file to STL with fine tessellation."""
    print(f"Converting: {step_path} -> {stl_path}")

    shape = Part.Shape()
    shape.read(step_path)

    mesh = MeshPart.meshFromShape(shape, LinearDeflection=0.1, AngularDeflection=0.5)
    mesh.write(stl_path)

    print(f"Done. STL written to: {stl_path}")


def main() -> None:
    """Run STEP to STL conversion for the default project model."""
    project_root = get_project_root()
    step_file = str(project_root / "assets" / "models" / "Box_5_loch.stp")
    stl_file = str(project_root / "assets" / "models" / "Box_5_loch.stl")
    convert(step_file, stl_file)


if __name__ == "__main__":
    main()
