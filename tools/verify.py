"""核对当前输出与基准。允许独立运行在不同操作系统，按字段比较 CSV。"""

import argparse
import csv
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def verify(out: Path, ref: Path):
    for name in ("summary", "functions", "changes", "transitions", "sensitivity", "errors"):
        file = name + ".csv"
        actual, expected = read(out / file), read(ref / file)
        # ast.dump 在不同解释器版本间可能改变字段。比较指标、位置和配对结果。
        if name == "functions":
            for table in [actual, expected]:
                idx = table[0].index("body_hash")
                for row in table:
                    row.pop(idx)
        if len(actual) != len(expected):
            raise ValueError(f"{file} 行数不同，实际 {len(actual)}，预期 {len(expected)}")
        for i, (a, b) in enumerate(zip(actual, expected), start=1):
            if a != b:
                raise ValueError(f"{file} 第 {i} 行不一致：{a} 与 {b}")
        print(f"OK  {file:20s}  {len(actual)-1} 条")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="待核对的输出目录，阈值应为 10")
    args = parser.parse_args()
    try:
        verify(args.folder, BASE / "results")
    except (OSError, ValueError, IndexError) as err:
        raise SystemExit(f"核对失败：{err}")
