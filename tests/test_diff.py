import unittest

from src.jsondiff import ADDED, CHANGED, REMOVED, diff_values, split_keys

BASE = {
    "id": "evt_1",
    "ts": 1712000000,
    "type": "invoice.paid",
    "data": {"amount": 1200, "currency": "usd", "tags": ["billing", "retry"]},
}

CANDIDATE = {
    "id": "evt_1",
    "ts": 1712000300,
    "type": "invoice.paid",
    "data": {
        "amount": 1500,
        "currency": "usd",
        "tags": ["billing", "retry", "manual"],
        "note": "late",
    },
}


class DiffValuesTest(unittest.TestCase):
    def test_identical_documents_report_nothing(self):
        self.assertEqual(diff_values(BASE, dict(BASE)), [])

    def test_changed_scalar_is_reported_once(self):
        paths = [path for _, path, _, _ in diff_values(BASE, CANDIDATE)]
        self.assertIn("ts", paths)
        self.assertIn("data.amount", paths)
        self.assertEqual(paths.count("data.amount"), 1)

    def test_added_and_removed_keys(self):
        changes = diff_values({"a": 1, "b": 2}, {"a": 1, "c": 3})
        kinds = {(kind, path) for kind, path, _, _ in changes}
        self.assertIn((REMOVED, "b"), kinds)
        self.assertIn((ADDED, "c"), kinds)

    def test_list_growth_uses_index_paths(self):
        changes = diff_values({"tags": ["a"]}, {"tags": ["a", "b"]})
        self.assertEqual(changes, [(ADDED, "tags[1]", None, "b")])

    def test_nested_dicts_recurse(self):
        changes = diff_values({"a": {"b": {"c": 1}}}, {"a": {"b": {"c": 2}}})
        self.assertEqual(changes[0][:2], (CHANGED, "a.b.c"))

    def test_bool_and_int_are_not_confused(self):
        changes = diff_values({"flag": True}, {"flag": 1})
        self.assertEqual(changes, [(CHANGED, "flag", True, 1)])

    def test_ignore_keys_apply_at_every_depth(self):
        ignore = split_keys("ts, note")
        changes = diff_values(BASE, CANDIDATE, ignore_keys=ignore)
        paths = [path for _, path, _, _ in changes]
        self.assertNotIn("ts", paths)
        self.assertNotIn("data.note", paths)
        self.assertIn("data.amount", paths)

    def test_split_keys_ignores_blank_entries(self):
        self.assertEqual(split_keys(" ts , ,id "), frozenset({"ts", "id"}))
        self.assertEqual(split_keys(""), frozenset())


if __name__ == "__main__":
    unittest.main()
