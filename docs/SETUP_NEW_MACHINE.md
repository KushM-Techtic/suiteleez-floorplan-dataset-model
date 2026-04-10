# Setup on a new machine

Use this checklist when cloning or copying this project to another computer.

## 1. Prerequisites

- **Python** 3.10 or newer (3.11+ recommended).
- **pip** (bundled with most Python installs).
- Optional: **Git**, if you are cloning from a remote repository.

This project is **Linux/macOS/Windows** friendly. Paths in docs assume a POSIX shell; on Windows, use PowerShell and adjust paths if needed.

## 2. Get the project

- Clone your repository, or copy the project folder to the new machine.

Note: `raw/` and large folders under `processed/images/` may be **gitignored**. You still need to create `raw/` locally and add your floor-plan files (see below).

## 3. Python environment

From the **repository root** (the directory that contains `scripts/` and `requirements.txt`):

```bash
cd /path/to/suiteleez-manually-product
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

### If `pip install` fails

- **PyMuPDF** and **Pillow** usually install from prebuilt wheels. If a build fails, install your OS build tools (e.g. compiler toolchain) or use a recent pip.
- Optional packages (`albumentations`, `opencv-python-headless`, `ezdxf`, `imagehash`, `shapely`) are listed for later pipeline steps; the minimal manifest flow needs **pandas**, **tqdm**, **pillow**, **pymupdf**.

## 4. Directory layout on disk

Create at least:

| Path | Purpose |
|------|---------|
| `raw/` | Your inputs: one subfolder per building (recommended) or loose files—see `scripts/prepare_manifest.py` behavior |
| `processed/manifests/` | Created by scripts if missing; holds versioned manifest CSVs |
| `processed/images/` | PDF page renders and similar (may be gitignored after generation) |

Example:

```bash
mkdir -p raw processed/manifests
# Put plans under raw/, e.g. raw/building_a/plan.pdf
```

## 5. Quick sanity check

```bash
source .venv/bin/activate
python scripts/prepare_manifest.py --raw-dir raw
```

You should get a new CSV under `processed/manifests/` and, for PDFs, PNGs under `processed/images/`.

## 6. Typical workflow after setup

Conceptual order (details in `docs/SKILL.md` and `docs/START_HERE.md`):

1. `prepare_manifest.py` — ingest / render PDFs, build manifest.
2. `split_manifest_by_building.py` (explicit lists) or `split_manifest_pdf_pages.py` (hashed % per `building_id`) — set `split` by building.
3. `create_annotation_task_lists.py` — CSV lists per split.
4. `build_annotation_inbox.py` — copy a subset of images for labeling.
5. `create_inbox_coco_skeleton.py` or `prepare_cvat_inbox_dataset.py` — empty COCO JSON + categories for CVAT or other tools.

Use **`split_manifest_by_building.py`** when you choose exactly which `building_id` is train/val/test. Use **`split_manifest_pdf_pages.py`** for a deterministic 70/15/15-style assignment by **`building_id`** (every page under a building shares one split). Do not use older manifests without `building_id` with the latter script—it now requires that column.

## 7. CVAT

Labeling can use **CVAT** or another tool. The upstream **CVAT application** is **not** required inside this repo; a local `cvat/` folder may appear if you clone it separately and is often gitignored. See [CVAT documentation](https://github.com/cvat-ai/cvat) for running the server.

## 8. Where to read next

| Doc | Content |
|-----|---------|
| `README.md` | Short overview and manifest command |
| `docs/START_HERE.md` | Annotation inbox paths and labeling order |
| `docs/SKILL.md` | Full ETL/EDA and COCO conventions |
| `docs/reference.md` | ETL/EDA mapping (Gearhart-style) to floor-plan assets |
| `docs/labeling_guidelines.md` | Polygon and taxonomy rules |
| `.cursor/rules/floor-plan-segmentation.mdc` | Project rules for dataset code |

## 9. Troubleshooting

- **`raw-dir does not exist`**: Create `raw/` and pass `--raw-dir` explicitly if you use a different folder name.
- **`No inputs found under raw-dir`**: Add at least one supported file (`.png`, `.jpg`, `.pdf`, `.dxf`/`.dwg` row is recorded but rasterization may be stubbed—see script warnings).
- **Permission errors** on `processed/`: Ensure you run commands from the repo root and that the disk is writable.
