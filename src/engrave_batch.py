"""Batch engrave names from names.txt into the bottom of a STL model.

Workflow:
1. Convert STEP -> STL if needed (via FreeCAD CLI)
2. Read STL bounding box (via numpy-stl)
3. For each name: call OpenSCAD to engrave and export individual STL

Usage:
    python engrave_batch.py
"""

import subprocess
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from stl import mesh as stl_mesh

from config import (
    CONVERT_SCRIPT,
    ENGRAVE_DEPTH,
    FONT_NAME,
    FONT_SIZE_MAX,
    FONT_SIZE_MIN,
    FREECADCMD_BIN,
    MODEL_WIDTH_USAGE,
    NAMES_FILE,
    OPENSCAD_BIN,
    OUTPUT_DIR,
    SCAD_FILE,
    STL_FILE,
)


def convert_step_to_stl():
    """Convert STEP to STL using FreeCAD headless CLI."""
    if STL_FILE.exists():
        print(f"STL already exists: {STL_FILE}")
        return

    print("Converting STEP -> STL via FreeCAD...")
    convert_script = CONVERT_SCRIPT
    result = subprocess.run(
        [FREECADCMD_BIN, str(convert_script)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print(f"FreeCAD STDERR:\n{result.stderr}")
        sys.exit(f"STEP->STL conversion failed (exit code {result.returncode})")
    print(result.stdout.strip())

    if not STL_FILE.exists():
        sys.exit(f"STL file was not created: {STL_FILE}")


def get_stl_bounds(stl_path: Path):
    """Return bounding box info: (center_x, center_y, bottom_z, width_x, width_y)."""
    m = stl_mesh.Mesh.from_file(str(stl_path))
    min_x, max_x = float(np.min(m.x)), float(np.max(m.x))
    min_y, max_y = float(np.min(m.y)), float(np.max(m.y))
    min_z = float(np.min(m.z))

    center_x = (min_x + max_x) / 2.0
    center_y = (min_y + max_y) / 2.0
    width_x = max_x - min_x
    width_y = max_y - min_y

    return center_x, center_y, min_z, width_x, width_y


def read_names(names_file: Path) -> list[tuple[str, str]]:
    """Read names and generate unique filenames for duplicates.

    Returns list of (name, filename_stem) tuples.
    Example: [("Johanna", "Johanna"), ("Johanna", "Johanna_2"), ("Johanna", "Johanna_3")]
    """
    with names_file.open(encoding="utf-8") as f:
        names = [line.strip() for line in f if line.strip()]

    # Count occurrences to detect duplicates
    counts = Counter(names)
    seen: dict[str, int] = {}
    result = []

    for name in names:
        if counts[name] == 1:
            result.append((name, name))
        else:
            seen[name] = seen.get(name, 0) + 1
            suffix = "" if seen[name] == 1 else f"_{seen[name]}"
            result.append((name, f"{name}{suffix}"))

    return result


def compute_font_size(name: str, model_width: float) -> float:
    """Compute font size so text fits within MODEL_WIDTH_USAGE of model width."""
    # Approximate: each character is ~0.6 * font_size wide
    char_width_ratio = 0.6
    available_width = model_width * MODEL_WIDTH_USAGE
    estimated_size = available_width / (len(name) * char_width_ratio)
    return max(FONT_SIZE_MIN, min(FONT_SIZE_MAX, estimated_size))


@dataclass
class EngraveParams:
    """Parameters for a single engraving operation."""

    center_x: float
    center_y: float
    bottom_z: float
    font_size: float


def engrave_single(
    name: str,
    output_path: Path,
    params: EngraveParams,
):
    """Call OpenSCAD to engrave a single name and export STL."""
    cmd = [
        OPENSCAD_BIN,
        "-o",
        str(output_path),
        "-D",
        f'NAME="{name}"',
        "-D",
        f"FONT_SIZE={params.font_size:.2f}",
        "-D",
        f"CENTER_X={params.center_x:.4f}",
        "-D",
        f"CENTER_Y={params.center_y:.4f}",
        "-D",
        f"BOTTOM_Z={params.bottom_z:.4f}",
        "-D",
        f"ENGRAVE_DEPTH={ENGRAVE_DEPTH}",
        "-D",
        f'BASE_MODEL="{STL_FILE}"',
        "-D",
        f'FONT_NAME="{FONT_NAME}"',
        str(SCAD_FILE),
    ]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def main():
    """Run the full batch engraving pipeline."""
    # Step 1: Ensure STL exists
    convert_step_to_stl()

    # Step 2: Get model bounds
    print(f"Reading STL bounds from: {STL_FILE}")
    center_x, center_y, bottom_z, width_x, width_y = get_stl_bounds(STL_FILE)
    print(f"  Center: ({center_x:.2f}, {center_y:.2f}), Bottom Z: {bottom_z:.2f}")
    print(f"  Size: {width_x:.2f} x {width_y:.2f} mm")

    # Step 3: Read names
    names = read_names(NAMES_FILE)
    print(f"Found {len(names)} names to engrave.\n")

    # Step 4: Create output directory
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Step 5: Batch engrave
    failed = []
    for i, (name, filestem) in enumerate(names, 1):
        output_path = OUTPUT_DIR / f"{filestem}.stl"
        font_size = compute_font_size(name, width_x)

        print(f"[{i:3d}/{len(names)}] {name} (font: {font_size:.1f}mm) -> {output_path.name}")

        result = engrave_single(
            name,
            output_path,
            EngraveParams(
                center_x=center_x,
                center_y=center_y,
                bottom_z=bottom_z,
                font_size=font_size,
            ),
        )
        if result.returncode != 0:
            print(f"  ERROR: {result.stderr.strip()[:200]}")
            failed.append((name, result.stderr.strip()[:200]))
        elif not output_path.exists():
            print("  ERROR: Output file not created")
            failed.append((name, "Output file not created"))

    # Summary
    print(f"\n{'=' * 50}")
    print(f"Done. {len(names) - len(failed)}/{len(names)} files created in: {OUTPUT_DIR}")
    if failed:
        print(f"\nFailed ({len(failed)}):")
        for name, err in failed:
            print(f"  - {name}: {err}")


if __name__ == "__main__":
    main()
