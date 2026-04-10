from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--inbox-dir",
        type=Path,
        default=Path("processed/annotation_inbox"),
        help="Folder containing train/val/test subfolders with PNGs.",
    )
    parser.add_argument(
        "--categories-json",
        type=Path,
        default=Path("processed/annotations/categories_v3.json"),
    )
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path("processed/annotation_inbox/coco_skeleton_inbox.json"),
    )
    parser.add_argument(
        "--relative-to",
        type=Path,
        default=Path("."),
        help="Make file_name relative to this directory.",
    )
    args = parser.parse_args()

    splits = ["train", "val", "test"]
    inbox_dir: Path = args.inbox_dir
    rel_root = args.relative_to.resolve()

    categories = json.loads(args.categories_json.read_text(encoding="utf-8"))

    images: list[dict] = []
    image_id = 1
    for split in splits:
        split_dir = inbox_dir / split
        if not split_dir.exists():
            continue

        for p in sorted(split_dir.glob("*.png")):
            with Image.open(p) as im:
                width, height = im.size

            try:
                file_name = str(p.resolve().relative_to(rel_root))
            except ValueError:
                file_name = str(p.resolve())

            images.append(
                {
                    "id": int(image_id),
                    "file_name": file_name,
                    "width": int(width),
                    "height": int(height),
                    # Not standard COCO, but harmless: some tooling ignores unknown fields.
                    "split": split,
                }
            )
            image_id += 1

    coco = {
        "info": {
            "description": "COCO skeleton for annotation inbox; annotations empty."
        },
        "licenses": [],
        "categories": categories,
        "images": images,
        "annotations": [],
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(coco, indent=2), encoding="utf-8")
    print(f"Wrote inbox COCO skeleton: {args.out_json}")
    print(f"Images: {len(images)}")


if __name__ == "__main__":
    main()
