from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import warnings
import zipfile
from pathlib import Path

from PIL import Image, UnidentifiedImageError


def _copy_or_transcode_png(src: Path, dst: Path) -> tuple[int, int]:
    """Write a valid PNG at dst; return (width, height)."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with Image.open(src) as im:
                w, h = im.size
                if (im.format or "").upper() == "PNG":
                    shutil.copy2(src, dst)
                else:
                    rgb = im.convert("RGB")
                    rgb.save(dst, "PNG")
                return w, h
    except UnidentifiedImageError:
        # Mislabeled AVIF/WebP/etc. as .png — ImageMagick often reads these when PIL cannot.
        convert_bin = shutil.which("convert")
        if convert_bin is None:
            raise RuntimeError(
                f"Could not read {src} with PIL and ImageMagick `convert` is not on PATH."
            )
        proc = subprocess.run(
            [convert_bin, str(src), str(dst)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(
                f"Could not read {src} (PIL and ImageMagick failed): "
                f"{proc.stderr or proc.stdout or 'no output'}"
            )
        with Image.open(dst) as im:
            return im.size


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Copy all PNGs under a source tree into images/<split>/ with "
            "000_stem.png names, write COCO skeleton JSON under annotations/, "
            "and zip for CVAT import (same layout as cvat_inbox_dataset_for_import_train.zip)."
        )
    )
    parser.add_argument(
        "--src-dir",
        type=Path,
        required=True,
        help="Root folder; all *.png files are found recursively.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        required=True,
        help="Dataset folder to create (will be removed if it exists).",
    )
    parser.add_argument(
        "--out-zip",
        type=Path,
        required=True,
        help="Path to the output .zip file.",
    )
    parser.add_argument(
        "--split",
        default="train",
        help="Split subfolder name under images/ (default: train).",
    )
    parser.add_argument(
        "--categories-json",
        type=Path,
        default=Path("processed/annotations/categories_v3.json"),
    )
    args = parser.parse_args()

    src_dir = args.src_dir.resolve()
    out_dir = args.out_dir.resolve()
    out_zip = args.out_zip.resolve()
    categories_path = args.categories_json.resolve()

    if not src_dir.is_dir():
        raise SystemExit(f"--src-dir is not a directory: {src_dir}")
    if not categories_path.is_file():
        raise SystemExit(f"Missing categories JSON: {categories_path}")

    pngs = sorted(src_dir.rglob("*.png")) + sorted(src_dir.rglob("*.PNG"))
    pngs = list(dict.fromkeys(pngs))
    if not pngs:
        raise SystemExit(f"No PNG files under {src_dir}")

    if out_dir.exists():
        shutil.rmtree(out_dir)
    train_dir = out_dir / "images" / args.split
    ann_dir = out_dir / "annotations"
    train_dir.mkdir(parents=True, exist_ok=True)
    ann_dir.mkdir(parents=True, exist_ok=True)

    categories = json.loads(categories_path.read_text(encoding="utf-8"))
    images: list[dict] = []
    for i, src in enumerate(pngs):
        dst_name = f"{i:03d}_{src.stem}.png"
        dst = train_dir / dst_name
        w, h = _copy_or_transcode_png(src, dst)
        rel = Path("images") / args.split / dst_name
        images.append(
            {
                "id": int(i + 1),
                "file_name": str(rel).replace("\\", "/"),
                "width": int(w),
                "height": int(h),
                "split": args.split,
            }
        )

    coco = {
        "info": {"description": "COCO skeleton for CVAT labeling (annotations empty)."},
        "licenses": [],
        "categories": categories,
        "images": images,
        "annotations": [],
    }
    skeleton_path = ann_dir / "coco_skeleton_inbox.json"
    skeleton_path.write_text(json.dumps(coco, indent=2), encoding="utf-8")

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    if out_zip.exists():
        out_zip.unlink()
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(train_dir.glob("*.png")):
            arc = p.relative_to(out_dir)
            zf.write(p, arc.as_posix())
        zf.write(skeleton_path, skeleton_path.relative_to(out_dir).as_posix())

    print(f"Images: {len(images)} -> {train_dir}")
    print(f"COCO skeleton: {skeleton_path}")
    print(f"Zip: {out_zip}")


if __name__ == "__main__":
    main()
