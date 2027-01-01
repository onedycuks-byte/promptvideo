import unittest
from pathlib import Path

from nassaurus.qa.contact_sheet import build_command


class ContactSheetCommandTests(unittest.TestCase):
    def test_builds_portrait_grid_command(self):
        command = build_command("ffmpeg", Path("input.mp4"), Path("out.jpg"),
                                1.0, 3, 3, 270, 480)
        self.assertEqual(command[0], "ffmpeg")
        self.assertTrue(any("fps=1.0" in part for part in command))
        self.assertTrue(any("tile=3x3:padding=12:margin=12" in part for part in command))
        self.assertEqual(command[-1], "out.jpg")

    def test_rejects_invalid_grid(self):
        with self.assertRaises(ValueError):
            build_command("ffmpeg", Path("in.mp4"), Path("out.jpg"),
                          1.0, 0, 3, 270, 480)

    def test_rejects_invalid_fps(self):
        with self.assertRaises(ValueError):
            build_command("ffmpeg", Path("in.mp4"), Path("out.jpg"),
                          0, 3, 3, 270, 480)


if __name__ == "__main__":
    unittest.main()
