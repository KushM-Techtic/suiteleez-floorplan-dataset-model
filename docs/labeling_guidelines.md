# Labeling Guidelines (COCO Polygon Segmentation)

This project uses building-level splits and COCO-style polygon segmentation for floor-plan elements:
- `walls`, `doors`, `windows`, `staircase`
- room polygons with `bedroom`, `kitchen`, `bathroom`, `living room`, `office`, `corridor`, `closet`, `elevator`

## 1) Annotation format rules
- Use **COCO polygon segmentation**: each instance must provide `segmentation` as polygon rings using pixel coordinates `[x1,y1,x2,y2,...]`.
- Coordinates must match the pixel space of the PNG you label (default ingest: `processed/images/<building_id>/<pdf_stem>/page_XXXX.png` from `prepare_manifest.py`, or the raster path recorded in your manifest).
- Ensure polygons are valid in pixel space:
  - all points inside the image bounds (allow a tiny numeric tolerance if your tool rounds)
  - polygons should have non-trivial area (avoid extremely thin/degenerate shapes)

## 2) Stable taxonomy
- Keep category `id` stable across the project.
- Canonical list for this repo: `processed/annotations/categories_v3.json` (also written as `categories.json` / `categories_v1.json` in older runs—do not change ids mid-project).

## 3) What to label first (recommended staging)
Because you only have 2 buildings, start small to get consistency:
1. Room polygons + room types (`bedroom`, `kitchen`, etc.)
2. Then doors/windows
3. Then walls/staircases

## 4) Room polygon conventions
- Label **each closed region** as a room polygon.
- If a room is split into multiple separated areas on the drawing, label them as separate instances (unless your downstream training expects multi-polygons).
- If your dataset/edit workflow later merges rooms, the merge operation must output updated polygons (and updated `area` / `bbox` if you store them).

## 5) Augmentation constraints (important)
This domain is orientation-sensitive:
- Do **not** apply vertical flips during training.
- Small rotations are acceptable only if labels rotate consistently and your preprocessing transforms polygons using the same geometry.

## 6) Quality gate checks (before training)
- Confirm category counts are non-zero for every class you plan to train.
- Spot-check images from both splits (`train` and `test`) for correct category mapping.
- Re-check polygon coordinate alignment by overlaying a handful of masks on the original images.

