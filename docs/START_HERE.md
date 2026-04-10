# START HERE (Floor Plan Segmentation)

This repo already prepared your dataset:
- rendered floor-plan PNG images
- a COCO skeleton JSON (categories defined, annotations empty)
- train/val/test task lists

## 1) Use the annotation inbox (easiest)
Open these folders:
- `processed/annotation_inbox/train`
- `processed/annotation_inbox/val`
- `processed/annotation_inbox/test`

Start with `train` only. Each image file name is like `000_page_0000.png` (index + original image name).

## Option A (recommended): CVAT import-ready dataset
If you want to use CVAT for polygon labeling, we prepared a CVAT-friendly folder:
- `processed/cvat_inbox_dataset/images/{train,val,test}/...png`
- COCO skeleton JSON: `processed/cvat_inbox_dataset/coco_skeleton_inbox.json`

## 2) What to label first (best-practice for speed)
1. Room polygons: `bedroom`, `kitchen`, `bathroom`, `living room`, `office`, `corridor`, `closet`, `elevator`
2. Then `door` and `window`
3. Then `wall` and `staircase`

## 3) How to label correctly (most important rules)
- Draw polygons in the image coordinate system of the PNGs you see in the inbox folders.
- Keep category names consistent with `processed/annotations/categories_v3.json`.
- Don’t worry about training yet; focus on consistent polygons.

## 4) COCO files you will use
- Categories:
  - `processed/annotations/categories_v3.json`
- Skeleton to import:
  - `processed/annotations/coco_skeleton_v3.json`

When your annotation tool exports COCO annotations JSON, merge them into the skeleton (or replace `annotations` inside it).

## 5) After you label
Tell me:
- what tool you used (CVAT / Label Studio / your own exporter)
- where the exported COCO JSON is located in the workspace

Then I’ll:
- validate polygons are inside image bounds
- run a quick “annotation coverage” report
- fix any category-id mismatches automatically

