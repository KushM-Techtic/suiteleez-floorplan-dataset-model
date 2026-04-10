from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--split-manifest",
        type=Path,
        required=True,
        help="CSV created by split_manifest_by_building.py",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("processed/annotations"),
        help="Where to write task lists.",
    )
    args = parser.parse_args()

    df = pd.read_csv(args.split_manifest)
    if (
        "image_path" not in df.columns
        or "split" not in df.columns
        or "building_id" not in df.columns
    ):
        raise SystemExit("split-manifest missing required columns")

    img_df = df[df["image_path"].notna()].copy()
    img_df["image_path"] = img_df["image_path"].astype(str)
    img_df["exists_on_disk"] = img_df["image_path"].apply(lambda s: Path(s).exists())

    missing = img_df[~img_df["exists_on_disk"]]
    if len(missing):
        raise SystemExit(
            f"Missing image files on disk: {len(missing)}. Example: {missing.iloc[0]['image_path']}"
        )

    args.out_dir.mkdir(parents=True, exist_ok=True)

    for split_name in ["train", "val", "test"]:
        part = img_df[img_df["split"] == split_name].copy()
        if len(part) == 0:
            continue

        # COCO skeleton uses image id = enumeration order; for task lists we only need file paths.
        out_csv = args.out_dir / f"annotation_task_list_{split_name}.csv"
        out = pd.DataFrame(
            {
                "split": split_name,
                "building_id": part["building_id"].values,
                "image_path": part["image_path"].values,
                # helpful for COCO tools that want a file name
                "file_name": part["image_path"].apply(lambda s: Path(s).name).values,
            }
        )
        out.to_csv(out_csv, index=False)
        print(f"Wrote {split_name} task list: {out_csv} ({len(out)} images)")


if __name__ == "__main__":
    main()
