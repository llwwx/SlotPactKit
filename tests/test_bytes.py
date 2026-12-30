"""Regression cases for bytes."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

import slotpactkit as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="bytes"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class BytesTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("bytes.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "bytes.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_matches_renderer(self):
        data = load()
        result = check()
        expected = [len(data["template"].format_map(row).encode()) for row in data["records"]]
        self.assertEqual(result["details"]["rendered_bytes"], expected)
        self.assertEqual(result["details"]["record_errors"][0]["over_by_bytes"], 3)
        self.assertTrue(check(max_rendered_bytes=15)["ok"])

    def test_unicode_and_large_repetition(self):
        value = "🍵" * 5000
        result = check(records=[{"topic": value}], template="{topic}" * 10000)
        self.assertEqual(result["details"]["rendered_bytes"], [200000000])
        self.assertNotIn(value, json.dumps(result, ensure_ascii=False))

    def test_missing_and_unrelated_values(self):
        result = check(records=[{}, {"topic": "a", "other": "ignored"}])
        self.assertEqual(result["details"]["rendered_bytes"], [None, 5])
        self.assertEqual(result["summary"]["bad_records"], 2)
        self.assertEqual(result["summary"]["over_budget_records"], 0)

    def test_zero_and_wrong_types(self):
        self.assertTrue(
            check(max_rendered_bytes=0, template="{topic}", records=[{"topic": ""}])["ok"]
        )
        for limit in (True, -1, 1.5, None, 10**9 + 1):
            with self.assertRaises(ValueError):
                check(max_rendered_bytes=limit)
