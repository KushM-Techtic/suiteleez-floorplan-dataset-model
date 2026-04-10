# Conceptual backbone: ETL and EDA (Gearhart-style, image pipeline)

This skill uses **End-to-End Data Science with SAS** (Gearhart, 2020) as a **conceptual** backbone: ETL and EDA **ideas**, not SAS programs. Translation is from tables to **raster floor plans**, **CAD-derived geometry**, and **COCO-style annotations**.

**Project `docs/`:** If your repository stores summaries, reading notes, or permitted excerpts from Gearhart (2020) under `docs/`, read those files when preparing data so terminology (phase names, quality gates) matches what your team documented. This file remains the default image/segmentation mapping when no project doc exists.

## ETL mapped to floor-plan ML data

| Phase | Tabular intuition | Floor-plan / segmentation analogue |
|--------|-------------------|---------------------------------------|
| **Extract** | Pull raw tables from source systems | Ingest DWG/DXF, PDF scans, PNG/JPG; preserve building, floor, and file lineage |
| **Transform** | Clean, join, derive features | Rasterize/normalize; fix geometry; align annotations to pixels; augment; dedup/crop |
| **Load** | Stage data for analytics / modeling | Versioned manifests, COCO JSON, train folder layout; documented splits |

Discipline that carries over from classic ETL:
1. **Source inventory:** building ID, floor, capture method (CAD vs scan), license, collection date.
2. **Schema alignment:** one polygon taxonomy and category IDs across all sources.
3. **Quality gates:** corrupt files, empty layers, empty annotations — quarantine with logged reasons (`warnings`, manifest flags).
4. **Lineage:** each manifest row traces to source file + pipeline/transform version.

## EDA mapped to images and labels

| EDA theme | Tabular | Image / annotation |
|-----------|---------|---------------------|
| **Structure** | Types of columns, keys | Resolution, channels, bit depth; PDF page count; DXF layer inventory |
| **Completeness** | Missing values | Missing expected classes; untyped rooms; pages without annotations |
| **Distribution** | Histograms, frequencies | Per-class counts or area; rooms per plan; counts by building |
| **Anomalies** | Outliers | Extreme aspect ratios, blank crops, misregistered scans, wrong DPI |
| **Relationships** | Correlations | Class co-occurrence; corridor adjacency (sanity checks for labels) |

Operational EDA for this domain: dimension statistics, blur proxies, duplicate/near-duplicate detection, annotation coverage (e.g. labeled floor area vs policy for unlabeled regions).

## Label taxonomy (COCO `categories`)

**Elements to segment or detect:** walls, doors, windows, staircases, rooms (closed regions).

**Room types (when the polygon is a room):** bedroom, kitchen, bathroom, living room, office, corridor, closet, elevator.

Keep `id` and `name` stable. If you maintain separate task heads (e.g. instances vs semantics), document how they map to COCO files or `categories` subsets.

