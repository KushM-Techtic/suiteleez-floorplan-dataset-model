from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--inbox-dir", type=Path, default=Path("processed/annotation_inbox")
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("processed/cvat_inbox_dataset")
    )
    parser.add_argument(
        "--categories-json",
        type=Path,
        default=Path("processed/annotations/categories_v3.json"),
    )
    args = parser.parse_args()

    splits = ["train", "val", "test"]
    inbox_dir: Path = args.inbox_dir
    out_dir: Path = args.out_dir

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    images_out = out_dir / "images"
    images_out.mkdir(parents=True, exist_ok=True)

    categories = json.loads(args.categories_json.read_text(encoding="utf-8"))

    images: list[dict] = []
    image_id = 1

    for split in splits:
        src_split = inbox_dir / split
        if not src_split.exists():
            continue

        dst_split = images_out / split
        dst_split.mkdir(parents=True, exist_ok=True)

        for p in sorted(src_split.glob("*.png")):
            dst = dst_split / p.name
            shutil.copy2(p, dst)

            with Image.open(dst) as im:
                w, h = im.size

            images.append(
                {
                    "id": int(image_id),
                    "file_name": str(Path("images") / split / p.name),
                    "width": int(w),
                    "height": int(h),
                    "split": split,
                }
            )
            image_id += 1

    coco = {
        "info": {"description": "COCO skeleton for CVAT labeling (annotations empty)."},
        "licenses": [],
        "categories": categories,
        "images": images,
        "annotations": [],
    }

    out_json = out_dir / "coco_skeleton_inbox.json"
    out_json.write_text(json.dumps(coco, indent=2), encoding="utf-8")
    print(f"Wrote CVAT inbox dataset: {out_json}")
    print(f"Images copied: {len(images)}")


if __name__ == "__main__":
    main()
