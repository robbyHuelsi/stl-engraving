# STL Engraving

Batch-engrave names into the bottom of 3D-printed boxes. Reads a list of names, converts a STEP model to STL, and uses OpenSCAD to engrave each unique name into an individual STL file ready for printing.

## Prerequisites

- **Python** >= 3.10
- **[uv](https://docs.astral.sh/uv/)** — package manager
- **[OpenSCAD](https://openscad.org/)** — for engraving (boolean text subtraction)
- **[FreeCAD](https://www.freecad.org/)** >= 1.1 — for STEP → STL conversion (headless CLI)

## Project Structure

```
├── assets/models/              # STEP source model (gitignored)
├── data/names.txt              # One name per line, duplicates allowed (gitignored)
├── output/
│   ├── print_manifest.md       # Generated: which STL to print how many times
│   └── stl/                    # Generated: one STL per unique name
├── scripts/
│   └── convert_step_to_stl.py  # FreeCAD headless STEP → STL conversion
├── src/
│   ├── config.py               # Paths and engraving parameters
│   └── engrave_batch.py        # Main batch pipeline
├── templates/
│   └── engrave_name.scad       # Parametric OpenSCAD engraving template
└── pyproject.toml              # Project config, dependencies, linter settings
```

## Setup

```bash
uv sync
```

## Required Input Files

These files are gitignored and must be provided manually:

| File | Description |
|---|---|
| `assets/models/foo_bar.stp` | STEP model of the box to engrave |
| `data/names.txt` | One name per line (duplicates are counted, not engraved twice) |

## Usage

```bash
cd src
uv run python engrave_batch.py
```

The pipeline:

1. Converts `assets/models/Box_5_loch.stp` → `.stl` via FreeCAD (skipped if STL exists)
2. Reads the STL bounding box to determine text placement
3. Reads `data/names.txt`, deduplicates, and computes font sizes
4. Writes `output/print_manifest.md` — a table of each STL and how many copies to print
5. Engraves each unique name via OpenSCAD → `output/stl/<name>.stl`

Output filenames are normalized to lowercase with underscores (e.g. `Anna-Maria` → `anna_maria.stl`).

## Configuration

All parameters are in [`src/config.py`](src/config.py):

| Parameter | Default | Description |
|---|---|---|
| `ENGRAVE_DEPTH` | `0.1` mm | Depth of the text engraving |
| `FONT_SIZE_MAX` | `8` mm | Maximum font size |
| `FONT_SIZE_MIN` | `3` mm | Minimum font size |
| `MODEL_WIDTH_USAGE` | `0.80` | Use max 80% of model width for text |
| `FONT_NAME` | `Antique Olive Std:style=Bold` | fontconfig font name |

## Linting & Type Checking

```bash
uv run ruff format src/ scripts/
uv run ruff check src/ scripts/
uv run mypy src/
```

Ruff is configured with `select = ["ALL"]` (all rules enabled, with a few targeted exceptions). See `pyproject.toml` for details.
