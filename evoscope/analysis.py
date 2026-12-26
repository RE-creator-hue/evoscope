"""扫描、汇总和版本配对。所有百分比以 0 到 100 为单位。"""

from collections import Counter
from math import ceil
from pathlib import Path
from statistics import mean, median
import tokenize

from .metrics import analyze_source

IGNORED = {".git", ".venv", "venv", "__pycache__", ".tox", "node_modules"}


def scan(project: str, version: str, root: Path) -> dict:
    """读取一个包，保留失败路径。严格模式由命令行决定。"""
    if not root.is_dir():
        raise ValueError(f"找不到源码目录 {root}。研究样本请先运行 python tools/fetch.py")
    functions, errors = [], []
    count = 0
    for path in sorted(root.rglob("*.py"), key=lambda p: p.as_posix()):
        relative = path.relative_to(root)
        if IGNORED.intersection(relative.parts) or path.is_symlink() or not path.is_file():
            continue
        count += 1
        try:
            with tokenize.open(path) as stream:
                functions.extend(analyze_source(stream.read(), relative.as_posix()))
        except (SyntaxError, UnicodeError, OSError, ValueError, RecursionError) as exc:
            errors.append({"path": relative.as_posix(), "reason": str(exc)})
    if not count:
        raise ValueError(f"{root} 下没有可分析的 .py 文件")
    return dict(project=project, version=version, files=count, errors=errors, functions=functions)


def pct(n, total):
    return round(100 * n / total, 3) if total else None


def summarize(snapshot: dict, threshold: int) -> dict:
    rows = snapshot["functions"]
    values = sorted(f["complexity"] for f in rows)
    n = len(rows)
    high = sum(v >= threshold for v in values)
    return dict(
        project=snapshot["project"], version=snapshot["version"], date=snapshot.get("date", ""),
        files=snapshot["files"], errors=len(snapshot["errors"]), functions=n,
        methods=sum(f["kind"] == "method" for f in rows),
        mean=round(mean(values), 3) if n else None, median=median(values) if n else None,
        p90=values[ceil(.9 * n) - 1] if n else None, maximum=max(values, default=None),
        high=high, high_pct=pct(high, n), doc_pct=pct(sum(f["has_docstring"] for f in rows), n),
        decisions=sum(values) - n,
    )


def match(before: list[dict], after: list[dict]):
    """精确 ID 优先。仅在同文件同类型、未匹配两侧指纹各唯一时提示改名。"""
    left = {f["id"]: f for f in before}
    right = {f["id"]: f for f in after}
    if len(left) != len(before) or len(right) != len(after):
        raise ValueError("同个版本出现重复函数 ID")
    for key in sorted(left.keys() & right.keys()):
        a, b = left.pop(key), right.pop(key)
        status = "same" if a["body_hash"] == b["body_hash"] else "modified"
        yield a, b, status

    def signature(f):
        return f["path"], f["kind"], f["body_hash"]

    lc = Counter(map(signature, left.values()))
    rc = Counter(map(signature, right.values()))
    by_sig = {signature(f): f for f in right.values()}
    for a in left.values():
        key = signature(a)
        if lc[key] == rc[key] == 1:
            b = by_sig[key]
            right.pop(b["id"])
            yield a, b, "rename_candidate"
        else:
            yield a, {}, "left_only"
    for b in right.values():
        yield {}, b, "right_only"


def diff(old: dict, new: dict, threshold: int):
    """拆解高复杂度数量变化，每行的 high_delta 相加应等于两版高复杂度数量差。"""
    if old["project"] != new["project"]:
        raise ValueError("不能跨项目配对")
    transitions = []
    for a, b, status in match(old["functions"], new["functions"]):
        before, after = a.get("complexity"), b.get("complexity")
        high_delta = int((after or 0) >= threshold) - int((before or 0) >= threshold)
        transitions.append(dict(
            project=new["project"], previous=old["version"], version=new["version"],
            status=status, old_id=a.get("id"), new_id=b.get("id"),
            old_line=a.get("lineno"), new_line=b.get("lineno"), before=before, after=after,
            delta=after - before if a and b else None, high_delta=high_delta,
        ))
    matched = [t for t in transitions if t["delta"] is not None]
    summary = dict(
        project=new["project"], previous=old["version"], version=new["version"],
        matched=len(matched), renames=sum(t["status"] == "rename_candidate" for t in matched),
        up=sum(t["delta"] > 0 for t in matched), down=sum(t["delta"] < 0 for t in matched),
        left_only=len(old["functions"]) - len(matched),
        right_only=len(new["functions"]) - len(matched),
        enter=sum(t["high_delta"] == 1 for t in matched),
        exit=sum(t["high_delta"] == -1 for t in matched),
        high_left=sum(t["status"] == "left_only" and t["high_delta"] == -1 for t in transitions),
        high_right=sum(t["status"] == "right_only" and t["high_delta"] == 1 for t in transitions),
    )
    return summary, transitions


def analyze(snapshots: list[dict], threshold: int) -> dict:
    if not snapshots or threshold < 1:
        raise ValueError("至少需要一个快照且阈值必须是正整数")
    seen, previous = set(), {}
    summaries, changes, transitions, sensitivity = [], [], [], []
    for snap in snapshots:
        name, version = snap["project"], snap["version"]
        if not name.strip() or not version.strip() or (name, version) in seen:
            raise ValueError("项目和版本不能为空，且项目内版本不能重复")
        seen.add((name, version))
        summary = summarize(snap, threshold)
        summaries.append(summary)
        for cutoff in sorted({8, 10, 12, threshold}):
            n = sum(f["complexity"] >= cutoff for f in snap["functions"])
            sensitivity.append(dict(project=name, version=version, threshold=cutoff,
                                    high=n, high_pct=pct(n, summary["functions"])))
        if name in previous:
            stats, rows = diff(previous[name], snap, threshold)
            changes.append(stats)
            transitions.extend(rows)
        previous[name] = snap
    return dict(summary=summaries, changes=changes, transitions=transitions, sensitivity=sensitivity)
