import unittest

from keyseq.domain.os_adaptation import OS_MACOS, OS_WINDOWS, adapt_relative_path, is_absolute_path


class OSAdaptationPathsTest(unittest.TestCase):
    def test_absolute_path_shapes(self):
        for path in (r"C:\folder\file.txt", "C:/folder/file.txt", r"\\server\share\file", "/Users/me/file", "~/file"):
            with self.subTest(path=path):
                self.assertTrue(is_absolute_path(path))

    def test_relative_path_shapes(self):
        for path in ("folder/file.txt", r"folder\file.txt", "C:folder/file.txt", "", "  "):
            with self.subTest(path=path):
                self.assertFalse(is_absolute_path(path))

    def test_windows_to_macos_replaces_backslashes(self):
        self.assertEqual(
            adapt_relative_path(r"assets\keyboard\layout.json", OS_WINDOWS, OS_MACOS),
            "assets/keyboard/layout.json",
        )

    def test_macos_to_windows_keeps_forward_slashes(self):
        path = "assets/keyboard/layout.json"
        self.assertEqual(adapt_relative_path(path, OS_MACOS, OS_WINDOWS), path)

    def test_same_os_keeps_relative_path(self):
        path = r"assets\keyboard\layout.json"
        self.assertEqual(adapt_relative_path(path, OS_WINDOWS, OS_WINDOWS), path)


if __name__ == "__main__":
    unittest.main()
