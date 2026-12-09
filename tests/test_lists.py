import unittest

from src.jsondiff import ADDED, CHANGED, REMOVED, diff_values, format_value


class ListPathTest(unittest.TestCase):
    def test_shrinking_list_reports_removed_tail(self):
        changes = diff_values({"items": [1, 2, 3]}, {"items": [1]})
        self.assertEqual(
            changes,
            [(REMOVED, "items[1]", 2, None), (REMOVED, "items[2]", 3, None)],
        )

    def test_root_list_paths_have_no_leading_dot(self):
        changes = diff_values([{"id": 1}], [{"id": 2}])
        self.assertEqual(changes, [(CHANGED, "[0].id", 1, 2)])

    def test_long_values_are_truncated(self):
        text = format_value({"blob": "x" * 200}, limit=20)
        self.assertLessEqual(len(text), 20)
        self.assertTrue(text.endswith("..."))


if __name__ == "__main__":
    unittest.main()
