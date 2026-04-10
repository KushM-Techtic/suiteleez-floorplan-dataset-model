# Floor Plan Segmentation Dataset (Starter)

This workspace is scaffolded for building a floor-plan dataset (walls/doors/windows/stairs/rooms + room types) using the workflow described in:
`docs/SKILL.md` / `docs/reference.md`.

**New machine?** Follow [`docs/SETUP_NEW_MACHINE.md`](docs/SETUP_NEW_MACHINE.md) (Python venv, `pip install`, folders, first run).

## What to do with your two floorplans
1. Copy your two inputs into `raw/`.
2. Run:
   - `python scripts/prepare_manifest.py --raw-dir raw`

The script will:
- detect file types (images, PDFs, DXF/DWG if supported),
- generate rendered page images for PDFs (into `processed/images/`),
- create a versioned manifest CSV in `processed/manifests/`.

## Expected folder layout
- `raw/`: your two floorplan inputs (CAD/DXF/DWG, PDF, PNG/JPG)
- `processed/images/`: rendered images (from PDFs or existing rasters)
- `processed/annotations/`: COCO JSON / label files (to be added when you have them)
- `processed/manifests/`: `manifest_vYYYY-MM-DD_*.csv`

## Next step after manifest
When you have either:
- existing COCO annotations, or
- a way to convert CAD to COCO polygons,

we’ll add an `ingest_to_coco.py` step that produces `coco.json` plus validated polygons.

