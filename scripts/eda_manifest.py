from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.manifest)

    required = {"building_id", "image_path", "width", "height", "page_index", "split"}
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise SystemExit(f"manifest missing columns: {missing}")

    image_rows = df["image_path"].notna().sum()
    cad_rows = df["image_path"].isna().sum()

    summary = {
        "rows_total": int(len(df)),
        "rows_with_image_path": int(image_rows),
        "rows_with_image_missing": int(cad_rows),
        "building_id_unique": int(df["building_id"].nunique()),
        "split_counts": df["split"].value_counts(dropna=False).to_dict(),
        "building_counts": df["building_id"].value_counts().to_dict(),
    }

    # Dimension stats only for image rows.
    img_df = df[df["image_path"].notna()].copy()
    if len(img_df):
        # Coerce numeric just in case CSV produced floats.
        img_df["width"] = pd.to_numeric(img_df["width"], errors="coerce")
        img_df["height"] = pd.to_numeric(img_df["height"], errors="coerce")
        summary["image_width"] = {
            "min": float(img_df["width"].min()),
            "max": float(img_df["width"].max()),
            "mean": float(img_df["width"].mean()),
        }
        summary["image_height"] = {
            "min": float(img_df["height"].min()),
            "max": float(img_df["height"].max()),
            "mean": float(img_df["height"].mean()),
        }

    out_json = args.out_dir / "eda_manifest_summary.json"
    out_csv = args.out_dir / "eda_manifest_by_building.csv"

    by_building = (
        df.groupby("building_id", dropna=False)
        .agg(
            rows=("building_id", "size"),
            rows_with_image_path=("image_path", lambda s: int(s.notna().sum())),
            min_width=("width", "min"),
            max_width=("width", "max"),
            min_height=("height", "min"),
            max_height=("height", "max"),
            splits=("split", lambda s: sorted(set(x for x in s.dropna().tolist()))),
        )
        .reset_index()
    )

    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    by_building.to_csv(out_csv, index=False)

    print(f"Wrote EDA summary: {out_json}")
    print(f"Wrote EDA by building: {out_csv}")


if __name__ == "__main__":
    main()
