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
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from stl import mesh as stl_mesh
from tqdm import tqdm

from config import (
    CONVERT_SCRIPT,
    ENGRAVE_DEPTH,
    FONT_NAME,
    FONT_SIZE_MAX,
    FONT_SIZE_MIN,
    FREECADCMD_BIN,
    MANIFEST_FILENAME,
    MODEL_WIDTH_USAGE,
    NAMES_FILE,
    OPENSCAD_BIN,
    OUTPUT_DIR,
    SCAD_FILE,
    STL_FILE,
)


@dataclass
class StlBounds:
    """Bounding box info of an STL model."""

    center_x: float
    center_y: float
    bottom_z: float
    width_x: float
    width_y: float


@dataclass
class EngraveParams:
    """Parameters for a single engraving operation."""

    center_x: float
    center_y: float
    bottom_z: float
    font_size: float


def main():
    """Run the full batch engraving pipeline."""
    # Step 1: Ensure STL exists
    convert_step_to_stl()

    # Step 2: Get model bounds
    print(f"Reading STL bounds from: {STL_FILE}")
    bounds = get_stl_bounds(STL_FILE)
    print(f"  Center: ({bounds.center_x:.2f}, {bounds.center_y:.2f}), Bottom Z: {bounds.bottom_z:.2f}")
    print(f"  Size: {bounds.width_x:.2f} x {bounds.width_y:.2f} mm")

    # Step 3: Read names (unique, with counts, font sizes, STL filenames)
    df = read_names(NAMES_FILE, bounds.width_x)
    print(f"Found {len(df)} unique names to engrave.\n")

    # Step 4: Create output directory
    (OUTPUT_DIR / "stl").mkdir(exist_ok=True, parents=True)

    # Step 5: Write print manifest
    write_print_manifest(df)

    # Step 6: Batch engrave (one STL per unique name)

    progress = tqdm(df.iterrows(), total=len(df), unit="name")
    for idx, row in progress:
        output_path = OUTPUT_DIR / "stl" / row.file
        progress.set_description(f"Engraving {row['name']}")

        result = engrave_single(
            row["name"],
            output_path,
            EngraveParams(
                center_x=bounds.center_x,
                center_y=bounds.center_y,
                bottom_z=bounds.bottom_z,
                font_size=row.font_size,
            ),
        )
        if result.returncode != 0:
            df.loc[idx, "status"] = "failed"
            df.loc[idx, "error"] = result.stderr.strip()[:200]
            print(f"  ERROR: {df.loc[idx, 'error']}")
        elif not output_path.exists():
            df.loc[idx, "status"] = "failed"
            df.loc[idx, "error"] = "Output file not created"
            print("  ERROR: Output file not created")
        else:
            df.loc[idx, "status"] = "ok"

    # Summary
    ok_count = (df["status"] == "ok").sum()
    failed_df = df[df["status"] == "failed"]
    print(f"Done. {ok_count}/{len(df)} files created in: {OUTPUT_DIR}")
    if not failed_df.empty:
        print(f"\nFailed ({len(failed_df)}):")
        for _, row in failed_df.iterrows():
            print(f"  - {row['name']}: {row['error']}")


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


def get_stl_bounds(stl_path: Path) -> StlBounds:
    """Return bounding box info of an STL model."""
    m = stl_mesh.Mesh.from_file(str(stl_path))
    min_x, max_x = float(np.min(m.x)), float(np.max(m.x))
    min_y, max_y = float(np.min(m.y)), float(np.max(m.y))
    min_z = float(np.min(m.z))

    return StlBounds(
        center_x=(min_x + max_x) / 2.0,
        center_y=(min_y + max_y) / 2.0,
        bottom_z=min_z,
        width_x=max_x - min_x,
        width_y=max_y - min_y,
    )


def read_names(names_file: Path, model_width: float) -> pd.DataFrame:
    """Read names, count duplicates, and compute font sizes and STL filenames.

    Returns a DataFrame with columns [name, copies, font_size, file]
    sorted alphabetically.
    """
    raw = pd.read_csv(names_file, header=None, names=["name"], dtype="string")
    raw["name"] = raw["name"].str.strip()
    raw = raw[raw["name"].astype(bool)]
    df = raw.groupby("name", sort=True).size().reset_index(name="copies")
    df = df.sort_values("name").reset_index(drop=True)
    df["font_size"] = compute_font_sizes(df["name"], model_width)
    df["file"] = df["name"].str.lower().str.replace(r"[\s-]+", "_", regex=True) + ".stl"
    df["status"] = "pending"
    df["error"] = ""
    return df


def compute_font_sizes(names: pd.Series, model_width: float) -> pd.Series:
    """Compute font sizes for all names (vectorized).

    Each character is approximated as ~0.6 * font_size wide.
    """
    char_width_ratio = 0.6
    available_width = model_width * MODEL_WIDTH_USAGE
    estimated = available_width / (names.str.len() * char_width_ratio)
    return estimated.clip(lower=FONT_SIZE_MIN, upper=FONT_SIZE_MAX)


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


def write_print_manifest(df: pd.DataFrame) -> None:
    """Write a Markdown file listing each STL and how often to print it."""
    manifest = df[["name", "file", "copies"]].copy()
    manifest.index = range(1, len(manifest) + 1)
    manifest.index.name = "#"

    total = manifest["copies"].sum()
    table = manifest.to_markdown()
    content = f"# Print Manifest\n\n**Total prints: {total}** ({len(manifest)} unique STL files)\n\n{table}\n"

    manifest_path = OUTPUT_DIR / MANIFEST_FILENAME
    manifest_path.write_text(content, encoding="utf-8")
    print(f"Print manifest written to: {manifest_path}")


if __name__ == "__main__":
    main()
