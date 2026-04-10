---
name: floor-plan-segmentation-dataset
description: Prepares ML datasets for architectural floor plan segmentation and room typing from DWG/DXF, PDF scans, and raster images. Covers ingestion, image EDA, COCO polygon annotations, cleaning, albumentations preprocessing (no vertical flip), building-level splits, versioned CSV manifests, and annotation interchange for interactive layout editors (e.g. merging rooms). Use when building training data for wall/door/window/stair/room detection, COCO-format labels, university or commercial floor plans, or web apps that consume or edit segmented plans.
---

# Floor plan segmentation — dataset preparation

## Conceptual flow (ETL / EDA)

Structure work like **extract → transform → load** and **exploratory data analysis** on non-tabular assets. For the mapping from tabular ETL/EDA (Gearhart, *End-to-End Data Science with SAS*, 2020) to images and annotations, see [reference.md](reference.md). If the **project repository** contains `docs/` notes or excerpts tied to that book, read them first and keep phase names aligned with the project doc; the skill’s reference is the image-native translation (not SAS code).

---

## 0. Domain context

**Sources:** university buildings, office complexes, large commercial spaces — DWG/CAD, PDF scans, PNG/JPG.

**Model goals:** detect and segment walls, doors, windows, staircases, and rooms; label each room by type. **Downstream:** users edit layouts in a web app (e.g. merge two rooms into one). Version exported COCO (or a project interchange format) after edits; manifest rows should reference `annotation_path` and optional `annotation_revision`.

---

## 1. File ingestion and format conversion

| Source | Library | Notes |
|--------|----------|-------|
| DWG/DXF | `ezdxf` | Load drawing; export floor-relevant layers to raster (render pipeline of your choice) or to a normalized vector intermediate; preserve units and scale metadata in the manifest. |
| PDF | `PyMuPDF` (`fitz`) | Iterate pages; render to image at chosen DPI; record page index and DPI per row. |
| PNG/JPG | `Pillow`, `OpenCV` | Load; consistent mode (e.g. RGB); record EXIF orientation if present. |

**Coding:** `pathlib.Path` for all paths; wrap multi-file work in `tqdm` iterators.

---

## 2. Image EDA

Aggregate into a pandas `DataFrame` for export alongside the manifest:
- **Dimensions:** width, height, aspect ratio; flag outliers (e.g. extremely thin strips).
- **Blur:** variance of Laplacian (OpenCV) or similar; low scores may indicate unusable scans.
- **Class distribution:** instance counts or area fractions per category from parsed COCO.
- **Corrupt / unreadable:** decode errors; empty PDF pages; DXF with no geometry — use `warnings.warn` with a clear message, not `print`.

Version EDA outputs with the dataset (CSV or small reports).

---

## 3. Annotation strategy (COCO JSON, polygons)

- **Format:** COCO-style JSON: `images`, `annotations` (each `segmentation` = list of polygon rings as flat `[x1,y1,...]`), `categories`.
- **Taxonomy (categories):**
  - **Structure / regions:** walls, doors, windows, staircases, rooms (closed regions).
  - **Room types** (for room polygons): bedroom, kitchen, bathroom, living room, office, corridor, closet, elevator.
- Stable integer `id` per category; maintain `name` ↔ `id` in code or small YAML/JSON in the repo.
- **Interactive edits:** define whether the web app re-exports COCO or uses a sidecar; geometric ops (e.g. room merge) must produce valid polygons and updated `area` / `bbox` if you keep them.

---

## 4. Data cleaning

- **Deduplication:** perceptual hashing (e.g. `imagehash`) on rendered rasters; near-duplicates — quarantine or merge with manifest pointers to canonical `image_id`.
- **Padding removal:** uniform borders (OpenCV contours or projection profiles); crop to content; **shift all polygon coordinates** to match.
- **Annotation coverage:** polygons inside image bounds, non-empty segments, minimum area; warn on buildings/floors with systematic gaps.

---

## 5. Preprocessing and augmentation (`albumentations`)

- **Letterbox resize** to a fixed max side or square size; preserve aspect ratio; pad with a constant; transform polygons with albumentations keypoint/polygon support consistent with your pipeline.
- **Normalize** to `[0, 1]` (or document ImageNet stats if the training recipe requires them) in manifest metadata or sidecar JSON.
- **Augmentations:** optional horizontal flip (confirm acceptability for your domain), **small-angle rotation** only if labels rotate consistently, brightness/contrast, mild noise.
- **Never apply vertical flip** — floor plans are orientation-sensitive (fixtures, text, accessibility cues).

Apply the **same** geometric transforms to image and polygon annotations.

---

## 6. Train / validation / test splitting

- Split at **building** (or site) level, **not** per image, to avoid leakage across crops/pages of the same facility.
- Few images per building: assign the whole building to one split or define a documented policy (e.g. pool small sites).

---

## 7. Dataset manifest (versioned CSV)

Use **pandas** to build and validate the manifest. Suggested columns:
- `manifest_version`, `dataset_version`
- `building_id`, `source_file`, `page_index` (PDF)
- `image_path`, `annotation_path`, `width`, `height`
- `split` (`train` / `val` / `test`)
- `ingest_transform_hash` or `pipeline_version` for reproducibility
- Optional: `annotation_revision` after interactive edits

Filename example: `manifest_v2026-04-02.csv`. Treat manifest generation as **load** in the ETL model.

---

## Coding conventions (enforce)

- **Language:** Python only for dataset code.
- **Paths:** `pathlib.Path` (resolve where needed); avoid `os.path.join` for new code.
- **Progress:** `tqdm` on file and record loops.
- **API style:** type hints on public functions; **docstrings** (purpose, parameters, returns; disk side effects).
- **Tabular outputs:** `pandas` for manifests and EDA summaries.
- **Data quality:** `warnings.warn` for recoverable issues; exceptions for hard failures. Do not use `print` for quality reporting.

For minimal patterns, see [examples.md](examples.md).

---

## End-to-end checklist (ETL order)

1. **Extract:** ingest DWG/PDF/raster with building IDs, DPI/scale, lineage.
2. **EDA:** dimensions, blur, corruption, class balance → tabular summaries.
3. **Transform (annotations):** COCO polygons, taxonomy, bounds checks; editor export rules if applicable.
4. **Transform (clean):** pHash dedup, padding crop + geometry shift, coverage validation.
5. **Transform (train assets):** albumentations (no vertical flip); document normalization.
6. **Load:** building-level splits; versioned manifest CSV via pandas.

---

## Quick checklist

- [ ] Ingest all modalities with documented DPI/scale and building IDs
- [ ] EDA: dimensions, blur, corruption, class balance
- [ ] COCO polygons aligned with taxonomy; bounds checks; post-edit versioning if web editor
- [ ] Dedup (pHash), padding crop with geometry update, coverage validation
- [ ] Albumentations: letterbox, normalize, augment — **no vertical flip**
- [ ] Splits by building; manifest versioned CSV with pandas

