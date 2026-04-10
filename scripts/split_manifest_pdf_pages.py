from __future__ import annotations

"""
Random (deterministic) train/val/test assignment by **building_id** for eligible image rows.

Splits are derived from a hash of each building's id so all pages/images for that building
share one split — consistent with project rules. Prefer explicit assignment via
`split_manifest_by_building.py` when you have few buildings.
"""

import argparse
import hashlib
from dataclasses import dataclass
from pathlib import Path

import pandas as pd


@dataclass(frozen=True)
class SplitPolicy:
    train_pct: int = 70
    val_pct: int = 15
    test_pct: int = 15
    seed: str = "v1"

    def __post_init__(self) -> None:
        total = self.train_pct + self.val_pct + self.test_pct
        if total != 100:
            raise ValueError(f"Split pct must sum to 100, got {total}")


def stable_bucket(key: str, policy: SplitPolicy) -> int:
    """
    Deterministically map a string key (e.g. building_id) to [0..99].
    Using sha256 so results are stable across runs/machines.
    """
    h = hashlib.sha256(f"{policy.seed}::{key}".encode("utf-8")).hexdigest()
    # take first 2 hex chars => 0..255 then mod 100 => 0..99
    b = int(h[:2], 16) % 100
    return b


def assign_split(bucket: int, policy: SplitPolicy) -> str:
    if bucket < policy.train_pct:
        return "train"
    if bucket < policy.train_pct + policy.val_pct:
        return "val"
    return "test"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Assign train/val/test by building_id (deterministic hash). "
            "All eligible image rows for a building share the same split."
        ),
        epilog=(
            "For explicit building→split assignment (recommended for very small datasets), "
            "use split_manifest_by_building.py instead."
        ),
    )
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)

    parser.add_argument("--train-pct", type=int, default=70)
    parser.add_argument("--val-pct", type=int, default=15)
    parser.add_argument("--test-pct", type=int, default=15)
    parser.add_argument("--seed", type=str, default="v1")

    # Optionally restrict to rasters under a path prefix (e.g. PDF renders only).
    parser.add_argument(
        "--only-rendered-pdf-pages",
        action="store_true",
        help=(
            "If set, only rows whose image_path starts with --rendered-prefix are split "
            "(useful to exclude raw rasters mixed with rendered pages)."
        ),
    )
    parser.add_argument(
        "--rendered-prefix",
        type=str,
        default="processed/images/",
        help="Prefix used when --only-rendered-pdf-pages is set (default matches prepare_manifest.py).",
    )

    args = parser.parse_args()

    policy = SplitPolicy(
        train_pct=args.train_pct,
        val_pct=args.val_pct,
        test_pct=args.test_pct,
        seed=args.seed,
    )

    df = pd.read_csv(args.manifest)
    if "image_path" not in df.columns or "source_file" not in df.columns:
        raise SystemExit("manifest must contain at least: image_path, source_file")
    if "building_id" not in df.columns:
        raise SystemExit(
            "manifest must contain building_id for building-level splits "
            "(use manifests from prepare_manifest.py)."
        )
    if "split" in df.columns:
        # We will overwrite split for image rows; keep non-image rows unchanged.
        df = df.drop(columns=["split"])

    df["split"] = None

    eligible = df["image_path"].notna()
    if args.only_rendered_pdf_pages:
        eligible = eligible & df["image_path"].astype(str).str.startswith(
            args.rendered_prefix
        )

    eligible_df = df.loc[eligible]
    if len(eligible_df) == 0:
        raise SystemExit("No eligible image rows found to split.")

    if eligible_df["building_id"].isna().any():
        raise SystemExit(
            "Eligible image rows must have non-null building_id for building-level splits."
        )

    split_by_building: dict[str, str] = {}
    for bid in eligible_df["building_id"].astype(str).unique():
        bucket = stable_bucket(bid, policy)
        split_by_building[bid] = assign_split(bucket, policy)

    for i in df.index[eligible].tolist():
        bid = str(df.at[i, "building_id"])
        df.at[i, "split"] = split_by_building[bid]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.out, index=False)

    img_df = df[df["image_path"].notna()].copy()
    dist = img_df["split"].value_counts(dropna=False).to_dict()
    n_buildings_split = eligible_df["building_id"].nunique()
    print(f"Wrote split manifest: {args.out}")
    print(f"Buildings assigned (eligible rows): {n_buildings_split}")
    print(f"Image-row split distribution: {dist}")


if __name__ == "__main__":
    main()
