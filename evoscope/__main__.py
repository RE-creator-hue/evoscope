"""命令行接口。入口示例见 python -m evoscope --help。"""

import argparse
import csv
import json
from pathlib import Path
import sys

from .analysis import analyze, scan
from .dashboard import render

BASE = Path(__file__).resolve().parent.parent
COLUMNS = {
    "functions": "project version id path qualname kind lineno end_lineno span complexity params "
                 "has_docstring is_async branch loop handler boolean comprehension case body_hash",
    "errors": "project version path reason",
    "changes": "project previous version matched renames up down left_only right_only enter exit high_left high_right",
    "transitions": "project previous version status old_id new_id old_line new_line before after delta high_delta",
}


def cell(value):
    # 对 Excel 打开时可能当作公式解释的外部文本做保护，JSON 保留原值。
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def export(folder: Path, snapshots: list[dict], threshold: int):
    tables = analyze(snapshots, threshold)
    data = dict(threshold=threshold, snapshots=snapshots)
    page = render(data)
    folder.mkdir(parents=True, exist_ok=True)
    for key in ("functions", "errors"):
        tables[key] = [dict(project=s["project"], version=s["version"], **entry)
                       for s in snapshots for entry in s[key]]
    for name, rows in tables.items():
        fields = COLUMNS[name].split() if name in COLUMNS else list(rows[0])
        with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: cell(v) for k, v in row.items()})
    (folder / "snapshots.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (folder / "index.html").write_text(page, encoding="utf-8", newline="\n")
    for row in tables["summary"]:
        print("{project} {version}  文件 {files}  失败 {errors}  函数 {functions}  "
              "高复杂度 {high}  占比 {high_pct}%".format(**row).replace("None%", "无定义"))
    print(f"结果已写入 {folder.resolve()}")


def collect(entries, strict):
    snapshots = []
    for name, version, root, date in entries:
        s = scan(name, version, root)
        if strict and s["errors"]:
            raise ValueError(f"{name} {version} 有解析失败，已停止：{s['errors'][0]}")
        if date:
            s["date"] = date
        snapshots.append(s)
    return snapshots


def main(argv=None):
    parser = argparse.ArgumentParser(description="EvoScope | Python 函数复杂度演化分析")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--out", type=Path, default=Path("build"), help="输出目录，默认 build")
    common.add_argument("--threshold", type=int, default=10, help="复杂度大于等于该值时计入，默认 10")
    commands = parser.add_subparsers(dest="command", required=True)
    replay = commands.add_parser("replay", parents=[common], help="离线重算已提供的函数记录")
    replay.add_argument("--input", type=Path, default=BASE / "results" / "snapshots.json")
    sample = commands.add_parser("study", parents=[common], help="在已下载的 10 个源码包上重新执行 AST 分析")
    sample.add_argument("--manifest", type=Path, default=BASE / "sources.json")
    local = commands.add_parser("scan", parents=[common], help="分析本地目录，按给定顺序比较版本")
    local.add_argument("--project", default="Local")
    local.add_argument("--strict", action="store_true", help="遇到解析错误立即失败")
    local.add_argument("pairs", nargs="+", metavar="版本=目录")
    args = parser.parse_args(argv)
    try:
        if args.threshold < 1:
            raise ValueError("阈值必须是正整数")
        if args.command == "replay":
            snapshots = json.loads(args.input.read_text(encoding="utf-8"))["snapshots"]
        elif args.command == "study":
            entries = json.loads(args.manifest.read_text(encoding="utf-8"))["sources"]
            snapshots = collect(((s["project"], s["version"], args.manifest.parent / s["root"],
                                  s["date"]) for s in entries), strict=True)
        else:
            entries = []
            for item in args.pairs:
                version, sep, path = item.partition("=")
                if not sep or not path or not version.strip():
                    raise ValueError("每个目录参数应写成 版本=目录")
                entries.append((args.project, version, Path(path), ""))
            snapshots = collect(entries, args.strict)
        export(args.out, snapshots, args.threshold)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"无法完成分析：{exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
