"""用可手工计数的小程序固定静态分析口径。"""

import unittest
from textwrap import dedent

from evoscope.metrics import analyze_source


def single(source):
    record, = analyze_source(dedent(source), "sample.py")
    return record


class DefinitionTests(unittest.TestCase):
    def test_direct_definitions_in_source_order(self):
        source = dedent("""
            raise RuntimeError("被测代码不能执行")
            if enabled:
                def conditional(): pass
            class A:
                class Nested:
                    def hidden(self): pass
                if enabled:
                    def optional(self): pass
                async def read(self):
                    def worker(): pass
            def run(): pass
        """)
        records = analyze_source(source, "pkg/io.py")
        self.assertEqual(
            [(r["id"], r["kind"], r["is_async"]) for r in records],
            [("pkg/io.py::A.read", "method", True), ("pkg/io.py::run", "function", False)],
        )

    def test_property_and_duplicate_names(self):
        source = dedent("""
            class A:
                @property
                def value(self): return 1
                @value.setter
                def value(self, x): pass
            class B:
                def value(self): pass
            def value(): pass
            def value(): pass
        """)
        records = analyze_source(source, "a.py")
        self.assertEqual([r["qualname"] for r in records],
                         ["A.value", "A.value#2", "B.value", "value", "value#2"])
        self.assertEqual(len({r["id"] for r in records}), len(records))

    def test_span_and_docstring(self):
        r = single('@decorator\ndef run():\n    "示例"\n\n    # 注释\n    return 0\n# 尾注释')
        self.assertEqual((r["lineno"], r["end_lineno"], r["span"]), (2, 6, 5))
        self.assertIs(r["has_docstring"], True)
        self.assertIs(single('def f(): ""')["has_docstring"], True)
        self.assertIs(single("def f(): return '文字'")["has_docstring"], False)

    def test_parameter_kinds(self):
        for args, expected in [
            ("", 0), ("self, /, x, *items, y=1, **opts", 4),
            ("cls, x, /, *, y", 2), ("x, self", 2), ("*args, **kwargs", 2),
        ]:
            with self.subTest(args=args):
                r = single(f"class A:\n    def f({args}): pass")
                self.assertEqual(r["params"], expected)

    def test_empty_module_and_invalid_syntax(self):
        self.assertEqual(analyze_source("# 无定义", "empty.py"), [])
        with self.assertRaises(SyntaxError) as caught:
            analyze_source("x = 1\ndef bad(:", "pkg/broken.py")
        self.assertEqual(caught.exception.filename, "pkg/broken.py")
        self.assertEqual(caught.exception.lineno, 2)


class ComplexityTests(unittest.TestCase):
    def test_branch_loop_and_short_circuit(self):
        r = single("""
            def f(xs):
                for x in xs:
                    if x and a and (b or c):
                        return 1 if x == a else 0
                    elif y:
                        while y:
                            y -= 1
                    else:
                        break
        """)
        # 基数 1，循环 2，if/elif 2，短路 3，条件表达式 1。
        self.assertEqual(r["complexity"], 9)
        self.assertEqual((r["branch"], r["loop"], r["boolean"]), (3, 2, 3))

    def test_async_for_and_exception_handlers(self):
        r = single("""
            async def f(items):
                try:
                    async for x in items:
                        await use(x)
                except (TypeError, ValueError):
                    pass
                except Exception:
                    raise
                finally:
                    cleanup()
        """)
        self.assertEqual(r["complexity"], 4)

    def test_comprehension_generators_and_filters(self):
        r = single("def f(xs): return [y for x in xs if x if x.ok for y in x if y or ok]")
        self.assertEqual(r["complexity"], 7)  # 基数 1 + 生成器 2 + 筛选 3 + or 1

    def test_match_with_guard_and_fallback(self):
        for fallback in ("_", "other", "_ as other", "2 | _"):
            with self.subTest(fallback=fallback):
                r = single(f"""
                    def f(x):
                        match x:
                            case 0 | 1: return 1
                            case _ if a and b: return 2
                            case {fallback}: return 3
                """)
                self.assertEqual(r["complexity"], 4)

    def test_skip_nested_scopes_defaults_and_decorators(self):
        r = single("""
            @decorator(a or b)
            def f(x=1 if a else 2):
                class Local:
                    flag = x and y
                def inner():
                    if x: return y
                async def worker():
                    while x: await use(x)
                return lambda y: y if x else 0
        """)
        self.assertEqual(r["complexity"], 1)


class FingerprintTests(unittest.TestCase):
    def test_rename_formatting_and_docstring(self):
        first = single('def old(x):\n    "说明"\n    return x+1')
        other = single("\n# 注释\ndef new(x): return x + 1")
        self.assertRegex(first["body_hash"], r"^[0-9a-f]{64}$")
        self.assertEqual(first["body_hash"], other["body_hash"])

    def test_meaningful_edits(self):
        original = single("def f(x): return x + 1")["body_hash"]
        for source in [
            "def f(x): return x + 2",
            "def f(x=0): return x + 1",
            "@wrap\ndef f(x): return x + 1",
            "async def f(x): return x + 1",
        ]:
            with self.subTest(source=source):
                self.assertNotEqual(single(source)["body_hash"], original)


if __name__ == "__main__":
    unittest.main()
