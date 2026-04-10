from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def default_categories() -> list[dict]:
    # Stable taxonomy based on `docs/SKILL.md`.
    # Note: This skeleton does not include polygons yet (annotations array is empty).
    names = [
        "wall",
        "door",
        "window",
        "staircase",
        "bedroom",
        "kitchen",
        "bathroom",
        "living room",
        "office",
        "corridor",
        "closet",
        "elevator",
    ]
    return [{"id": i + 1, "name": n} for i, n in enumerate(names)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-categories", type=Path, default=None)
    parser.add_argument(
        "--relative-to",
        type=Path,
        default=Path("."),
        help="Make COCO image file_name relative to this path.",
    )
    args = parser.parse_args()

    df = pd.read_csv(args.manifest)
    if (
        "image_path" not in df.columns
        or "width" not in df.columns
        or "height" not in df.columns
    ):
        raise SystemExit(
            "manifest missing required columns for COCO skeleton generation"
        )

    img_df = df[df["image_path"].notna()].copy()
    if len(img_df) == 0:
        raise SystemExit("No image_path rows found. Render PDFs to images first.")

    img_df["width"] = pd.to_numeric(img_df["width"], errors="coerce")
    img_df["height"] = pd.to_numeric(img_df["height"], errors="coerce")

    rel_root = args.relative_to.resolve()

    images: list[dict] = []
    for idx, row in img_df.reset_index(drop=True).iterrows():
        img_path = Path(str(row["image_path"])).resolve()
        try:
            file_name = str(img_path.relative_to(rel_root))
        except ValueError:
            # If relative_to doesn't work (different root), fall back to absolute.
            file_name = str(img_path)

        images.append(
            {
                "id": int(idx + 1),
                "file_name": file_name,
                "width": int(row["width"]) if pd.notna(row["width"]) else None,
                "height": int(row["height"]) if pd.notna(row["height"]) else None,
                "split": row.get("split", None),
                "building_id": row.get("building_id", None),
                "page_index": row.get("page_index", None),
            }
        )

    coco = {
        "info": {
            "description": "COCO skeleton generated from manifest; annotations empty."
        },
        "licenses": [],
        "categories": default_categories(),
        "images": images,
        "annotations": [],
    }

    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(coco, indent=2), encoding="utf-8")

    if args.out_categories is not None:
        args.out_categories.parent.mkdir(parents=True, exist_ok=True)
        args.out_categories.write_text(
            json.dumps(coco["categories"], indent=2), encoding="utf-8"
        )

    print(f"Wrote COCO skeleton: {args.out_json}")
    print(f"Images: {len(images)}; Annotations: 0")


if __name__ == "__main__":
    main()
