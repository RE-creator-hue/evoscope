"""检查离线页面的输出契约。解析 HTML，验证内嵌 JSON 可无损读回。"""

import json
import unittest
from html.parser import HTMLParser

from evoscope.dashboard import render


class PageParser(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.tags = []
        self.payload = ""
        self.in_data = False
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        self.tags.append((tag, fields))
        self.in_data = tag == "script" and fields.get("id") == "data"

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_data = False

    def handle_data(self, data):
        if self.in_data:
            self.payload += data


class DashboardTests(unittest.TestCase):
    def test_untrusted_name_is_data_only(self):
        name = '包</script><img src="bad"><script>hello()</script>&"'
        data = {"threshold": 11, "snapshots": [
            {"project": name, "version": "1.2", "files": 1, "functions": [], "errors": []}
        ]}
        page = PageParser(render(data))
        self.assertEqual(data, json.loads(page.payload))
        self.assertNotIn("<", page.payload)
        self.assertNotIn("img", [tag for tag, _ in page.tags])
        self.assertEqual(sum(tag == "script" for tag, _ in page.tags), 2)

    def test_no_external_resources_or_duplicate_ids(self):
        page = PageParser(render({"threshold": 10, "snapshots": []}))
        ids = [attrs["id"] for _, attrs in page.tags if "id" in attrs]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue({"project", "version", "search", "sort", "filter"} <= set(ids))
        for tag, attrs in page.tags:
            self.assertFalse({"src", "href", "srcset"} & set(attrs), tag)

    def test_order_and_threshold_preserved(self):
        data = {"threshold": 8, "snapshots": [
            {"project": "测试", "version": v, "files": 1, "functions": [], "errors": []}
            for v in ("1.9", "1.10")
        ]}
        self.assertEqual(json.loads(PageParser(render(data)).payload), data)

    def test_reject_non_json_number(self):
        with self.assertRaises(ValueError):
            render({"threshold": float("inf"), "snapshots": []})
