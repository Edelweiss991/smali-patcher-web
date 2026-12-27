import unittest

from app import preview_config


class PreviewConfigTests(unittest.TestCase):
    def test_replaces_only_matching_key_and_preserves_line_endings(self):
        source = "# config\r\nframework.mode = old\r\nother.mode=keep\r\n"
        result = preview_config(source, "framework.mode", "new")
        self.assertEqual(result, "# config\r\nframework.mode = new\r\nother.mode=keep\r\n")

    def test_rejects_duplicate_key(self):
        with self.assertRaisesRegex(ValueError, "more than once"):
            preview_config("mode=one\nmode=two\n", "mode", "three")

    def test_rejects_missing_key(self):
        with self.assertRaisesRegex(ValueError, "No matching"):
            preview_config("mode=one\n", "unknown", "two")

    def test_rejects_multiline_value(self):
        with self.assertRaisesRegex(ValueError, "one line"):
            preview_config("mode=one\n", "mode", "two\nother=bad")


if __name__ == "__main__":
    unittest.main()
