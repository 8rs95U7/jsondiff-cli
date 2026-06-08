import io
import json
import tempfile
import unittest
from pathlib import Path

from src.jsondiff import main, run


def write_json(directory: Path, name: str, payload) -> Path:
    path = directory / name
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


class CliTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = run(list(argv), stdout=out, stderr=err)
        return code, out.getvalue(), err.getvalue()

    def test_identical_files_exit_zero(self):
        left = write_json(self.dir, "a.json", {"id": 1, "ts": 5})
        right = write_json(self.dir, "b.json", {"id": 1, "ts": 6})
        code, out, _ = self.call(str(left), str(right), "--ignore-keys", "ts")
        self.assertEqual(code, 0)
        self.assertIn("no structural differences", out)

    def test_differences_exit_one(self):
        left = write_json(self.dir, "a.json", {"data": {"amount": 1200}})
        right = write_json(self.dir, "b.json", {"data": {"amount": 1500}})
        code, out, _ = self.call(str(left), str(right))
        self.assertEqual(code, 1)
        self.assertIn("~ data.amount", out)

    def test_json_format_emits_records(self):
        left = write_json(self.dir, "a.json", {"a": 1})
        right = write_json(self.dir, "b.json", {"a": 2})
        code, out, _ = self.call(str(left), str(right), "--format", "json")
        self.assertEqual(code, 1)
        records = json.loads(out)
        self.assertEqual(records[0]["kind"], "changed")
        self.assertEqual(records[0]["path"], "a")

    def test_invalid_json_exits_two(self):
        left = self.dir / "broken.json"
        left.write_text("{not json", encoding="utf-8")
        right = write_json(self.dir, "b.json", {"a": 1})
        code, _, err = self.call(str(left), str(right))
        self.assertEqual(code, 2)
        self.assertIn("invalid json", err)

    def test_missing_file_exits_two(self):
        right = write_json(self.dir, "b.json", {"a": 1})
        code, _, err = self.call(str(self.dir / "nope.json"), str(right))
        self.assertEqual(code, 2)
        self.assertIn("cannot read input", err)

    def test_main_wraps_run(self):
        left = write_json(self.dir, "a.json", {"a": 1})
        self.assertEqual(main([str(left), str(left)]), 0)


if __name__ == "__main__":
    unittest.main()
