from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)

    parser.add_argument(
        "--train",
        nargs="*",
        default=None,
        help="building_id(s) to put in train. If omitted, default: first building_id.",
    )
    parser.add_argument(
        "--test",
        nargs="*",
        default=None,
        help="building_id(s) to put in test. If omitted, default: second building_id (if present).",
    )
    parser.add_argument(
        "--val",
        nargs="*",
        default=None,
        help="building_id(s) to put in val. Default: empty.",
    )
    args = parser.parse_args()

    df = pd.read_csv(args.manifest)
    if "building_id" not in df.columns:
        raise SystemExit("manifest is missing required column: building_id")

    building_ids = sorted(df["building_id"].dropna().unique().tolist())
    if not building_ids:
        raise SystemExit("No building_id values found.")

    if args.train is None:
        train_ids = [building_ids[0]]
    else:
        train_ids = list(args.train)

    if args.test is None:
        test_ids = [building_ids[1]] if len(building_ids) > 1 else []
    else:
        test_ids = list(args.test)

    val_ids = list(args.val) if args.val is not None else []

    assigned = set(train_ids) | set(test_ids) | set(val_ids)
    missing = [b for b in building_ids if b not in assigned]
    if missing:
        raise SystemExit(
            f"Not all building_ids are assigned to a split. Missing: {missing}. "
            f"Provide --train/--val/--test explicitly."
        )

    def split_for(bid: str) -> str | None:
        if bid in train_ids:
            return "train"
        if bid in val_ids:
            return "val"
        if bid in test_ids:
            return "test"
        return None

    df["split"] = df["building_id"].apply(split_for)

    # Keep output deterministic and simple for COCO generation later.
    df.to_csv(args.out, index=False)
    print(f"Wrote split manifest: {args.out}")
    print(
        "Split counts:",
        df["split"].value_counts(dropna=False).to_dict(),
    )


if __name__ == "__main__":
    main()
