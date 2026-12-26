"""从单个 Python 源文件提取函数级指标。仅读取 AST，不导入目标模块。"""

import ast
import hashlib
from collections import Counter
from collections.abc import Iterator
from copy import copy


_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_SCOPES = (*_FUNCTIONS, ast.ClassDef, ast.Lambda)
_DECISIONS = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler)


def _irrefutable(pattern: ast.pattern) -> bool:
    """不看守卫时，通配、变量捕获及其 as / or 组合可能匹配任意值。"""
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or _irrefutable(pattern.pattern)
    if isinstance(pattern, ast.MatchOr):
        return any(_irrefutable(item) for item in pattern.patterns)
    return False


class _Complexity(ast.NodeVisitor):
    """按语法判定点计分。只从当前函数体进入，排除默认值和装饰器。"""

    def __init__(self) -> None:
        self.counts = dict(branch=0, loop=0, handler=0, boolean=0, comprehension=0, case=0)

    @property
    def score(self) -> int:
        return 1 + sum(self.counts.values())

    def generic_visit(self, node: ast.AST) -> None:
        if isinstance(node, _SCOPES):
            return  # 内层作用域的分支不归入当前函数
        if isinstance(node, _DECISIONS):
            if isinstance(node, (ast.If, ast.IfExp)):
                self.counts["branch"] += 1  # elif 在 AST 中也是一个 If
            elif isinstance(node, ast.ExceptHandler):
                self.counts["handler"] += 1
            else:
                self.counts["loop"] += 1
        elif isinstance(node, ast.BoolOp):
            self.counts["boolean"] += len(node.values) - 1  # a and b and c 有两个短路点
        elif isinstance(node, ast.comprehension):
            self.counts["comprehension"] += 1 + len(node.ifs)  # 每个生成器和每个筛选条件
        elif isinstance(node, ast.match_case):
            if node.guard is not None or not _irrefutable(node.pattern):
                self.counts["case"] += 1
        super().generic_visit(node)


def _parameter_count(args: ast.arguments) -> int:
    positional = args.posonlyargs + args.args
    count = len(positional) + len(args.kwonlyargs)
    if positional and positional[0].arg in {"self", "cls"}:
        count -= 1
    return count + int(args.vararg is not None) + int(args.kwarg is not None)


def _fingerprint(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """保留签名、装饰器和嵌套定义，仅去掉本函数名称、文档串和位置。"""
    normalized = copy(node)
    normalized.name = "_"
    if ast.get_docstring(node, clean=False) is not None:
        normalized.body = node.body[1:]
    tree = ast.dump(normalized, include_attributes=False)
    return hashlib.sha256(tree.encode("utf-8")).hexdigest()


def _definitions(
    module: ast.Module,
) -> Iterator[tuple[str, str, ast.FunctionDef | ast.AsyncFunctionDef]]:
    """按源码顺序检查两层语句列表，跳过条件定义、嵌套函数和嵌套类。"""
    for item in module.body:
        if isinstance(item, _FUNCTIONS):
            yield item.name, "function", item
        elif isinstance(item, ast.ClassDef):
            for child in item.body:
                if isinstance(child, _FUNCTIONS):
                    yield f"{item.name}.{child.name}", "method", child


def analyze_source(source: str, path: str) -> list[dict]:
    """分析包根目录下的相对 POSIX 路径 path，解析失败时抛出原始 SyntaxError。

    同名定义按出现顺序追加 #2、#3 等后缀，以保留属性的 getter、setter 等。
    span 含定义首尾行及其间的注释和空行，不含定义上方的装饰器。
    """
    module = ast.parse(source, filename=path)
    counts: Counter[str] = Counter()
    records = []
    for name, kind, node in _definitions(module):
        counts[name] += 1
        qualname = name if counts[name] == 1 else f"{name}#{counts[name]}"
        visitor = _Complexity()
        for statement in node.body:
            visitor.visit(statement)
        records.append({
            "id": f"{path}::{qualname}",
            "path": path,
            "qualname": qualname,
            "kind": kind,
            "lineno": node.lineno,
            "end_lineno": node.end_lineno,
            "span": node.end_lineno - node.lineno + 1,
            "complexity": visitor.score,
            **visitor.counts,
            "params": _parameter_count(node.args),
            "has_docstring": ast.get_docstring(node, clean=False) is not None,
            "is_async": isinstance(node, ast.AsyncFunctionDef),
            "body_hash": _fingerprint(node),
        })
    return records
