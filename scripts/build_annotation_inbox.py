from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import pandas as pd


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--task-list-dir", type=Path, default=Path("processed/annotations")
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("processed/annotation_inbox")
    )
    parser.add_argument("--count-train", type=int, default=20)
    parser.add_argument("--count-val", type=int, default=10)
    parser.add_argument("--count-test", type=int, default=5)
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)

    def load(split_name: str) -> pd.DataFrame:
        path = args.task_list_dir / f"annotation_task_list_{split_name}.csv"
        if not path.exists():
            raise SystemExit(f"Missing task list: {path}")
        return pd.read_csv(path)

    for split_name, limit in [
        ("train", args.count_train),
        ("val", args.count_val),
        ("test", args.count_test),
    ]:
        df = load(split_name)
        df = df.head(limit)

        out_split = args.out_dir / split_name
        out_split.mkdir(parents=True, exist_ok=True)

        # Copy into flat namespace so labeling tools are easier to use.
        for i, row in df.reset_index(drop=True).iterrows():
            src = Path(str(row["image_path"]))
            dst = out_split / f"{i:03d}_{src.stem}.png"
            shutil.copy2(src, dst)

        print(f"Wrote inbox for {split_name}: {len(df)} images -> {out_split}")


if __name__ == "__main__":
    main()
