from __future__ import annotations

import argparse
import hashlib
import warnings
from datetime import date
from pathlib import Path

import pandas as pd
from tqdm import tqdm


def _hash_str(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:12]


def _is_image_suffix(suffix: str) -> bool:
    return suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}


def _is_pdf_suffix(suffix: str) -> bool:
    return suffix.lower() == ".pdf"


def _is_cad_suffix(suffix: str) -> bool:
    return suffix.lower() in {".dxf", ".dwg"}


def _iter_files_with_depth(root: Path, max_depth: int) -> list[Path]:
    """
    Return files under root where relative depth <= max_depth.

    Depth is measured as number of path components below root.
    Example: root/subdir/file has depth=2.
    """
    files: list[Path] = []
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        depth = len(rel.parts)
        if depth <= max_depth:
            files.append(p)
    return sorted(files)


def _iter_sources(raw_dir: Path, max_depth: int) -> list[tuple[str, list[Path]]]:
    """
    Treat each direct child of raw_dir as one "source".
    - If it's a directory, include supported files up to `max_depth` deep.
    - If it's a file, it is itself the source.
    """
    sources: list[tuple[str, list[Path]]] = []
    for child in sorted(raw_dir.iterdir()):
        if child.is_dir():
            files = _iter_files_with_depth(child, max_depth=max_depth)
            sources.append((child.name, files))
        elif child.is_file():
            sources.append((child.stem, [child]))
    return sources


def process_image(image_path: Path) -> dict:
    from PIL import Image

    with Image.open(image_path) as im:
        # Some image types can report orientation metadata; for dataset prep we
        # rely on the decoded pixel dimensions.
        width, height = im.size
    return {"width": int(width), "height": int(height)}


def process_pdf(pdf_path: Path, out_dir: Path, dpi: int) -> list[dict]:
    import fitz  # PyMuPDF
    from PIL import Image

    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(str(pdf_path))

    rows: list[dict] = []
    for page_index in tqdm(range(doc.page_count), desc=f"pages: {pdf_path.name}"):
        page = doc.load_page(page_index)
        pix = page.get_pixmap(dpi=dpi)

        out_path = out_dir / f"page_{page_index:04d}.png"
        pix.save(str(out_path))

        # Read dimensions from the saved raster.
        with Image.open(out_path) as im:
            width, height = im.size

        rows.append(
            {
                "page_index": int(page_index),
                "image_path": str(out_path),
                "width": int(width),
                "height": int(height),
            }
        )

    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=Path("raw"))
    parser.add_argument(
        "--max-depth",
        type=int,
        default=2,
        help="For directory sources, how deep to scan for files (relative depth).",
    )
    parser.add_argument(
        "--dataset-version",
        type=str,
        default="v0",
        help="Logical dataset version label stored in the manifest filename and rows.",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=250,
        help="Render DPI used when converting PDFs to page images.",
    )
    parser.add_argument(
        "--manifest-out",
        type=Path,
        default=Path("processed/manifests"),
    )
    parser.add_argument(
        "--images-out",
        type=Path,
        default=Path("processed/images"),
        help="Directory for rendered PDF page images.",
    )
    args = parser.parse_args()

    raw_dir: Path = args.raw_dir
    if not raw_dir.exists():
        raise SystemExit(f"raw-dir does not exist: {raw_dir}")

    pipeline_version = f"prepare_manifest.py:dpi={args.dpi}"
    transform_hash = _hash_str(pipeline_version)

    sources = _iter_sources(raw_dir, max_depth=args.max_depth)
    if not sources:
        raise SystemExit(f"No inputs found under raw-dir: {raw_dir}")

    rows: list[dict] = []
    cad_count = 0
    unsupported_count = 0

    for building_id, files in tqdm(sources, desc="sources"):
        for p in files:
            if not p.exists() or not p.is_file():
                continue

            suffix = p.suffix.lower()

            if _is_image_suffix(suffix):
                meta = process_image(p)
                rows.append(
                    {
                        "manifest_version": "v1",
                        "dataset_version": args.dataset_version,
                        "building_id": building_id,
                        "source_file": str(p),
                        "page_index": None,
                        "image_path": str(p),
                        "annotation_path": None,
                        "width": meta["width"],
                        "height": meta["height"],
                        "split": None,
                        "pipeline_version": pipeline_version,
                        "ingest_transform_hash": transform_hash,
                        "annotation_revision": None,
                    }
                )
                continue

            if _is_pdf_suffix(suffix):
                # IMPORTANT:
                # Multiple PDFs often have the same page indices (page_0000, page_0001, ...).
                # To prevent overwriting previously rendered pages, store each PDF in its own subfolder.
                out_img_dir = args.images_out / building_id / p.stem
                pdf_rows = process_pdf(p, out_img_dir, dpi=args.dpi)
                for rr in pdf_rows:
                    rows.append(
                        {
                            "manifest_version": "v1",
                            "dataset_version": args.dataset_version,
                            "building_id": building_id,
                            "source_file": str(p),
                            "page_index": rr["page_index"],
                            "image_path": rr["image_path"],
                            "annotation_path": None,
                            "width": rr["width"],
                            "height": rr["height"],
                            "split": None,
                            "pipeline_version": pipeline_version,
                            "ingest_transform_hash": transform_hash,
                            "annotation_revision": None,
                        }
                    )
                continue

            if _is_cad_suffix(suffix):
                cad_count += 1
                rows.append(
                    {
                        "manifest_version": "v1",
                        "dataset_version": args.dataset_version,
                        "building_id": building_id,
                        "source_file": str(p),
                        "page_index": None,
                        "image_path": None,
                        "annotation_path": None,
                        "width": None,
                        "height": None,
                        "split": None,
                        "pipeline_version": pipeline_version,
                        "ingest_transform_hash": transform_hash,
                        "annotation_revision": None,
                    }
                )
                continue

            unsupported_count += 1

    df = pd.DataFrame(rows)
    stamp = date.today().isoformat()
    args.manifest_out.mkdir(parents=True, exist_ok=True)
    out_path = args.manifest_out / f"manifest_v{stamp}_{args.dataset_version}.csv"
    df.to_csv(out_path, index=False)

    print(f"Wrote manifest: {out_path}")
    print(f"Rows: {len(df)}")
    if cad_count:
        warnings.warn(
            f"Found {cad_count} CAD files, but CAD-to-raster conversion is not implemented "
            f"in prepare_manifest.py. Provide pre-rendered rasters or add a DXF/DWG rasterization step.",
            UserWarning,
        )
    if unsupported_count:
        warnings.warn(
            f"Unsupported files ignored: {unsupported_count}",
            UserWarning,
            stacklevel=1,
        )


if __name__ == "__main__":
    main()
