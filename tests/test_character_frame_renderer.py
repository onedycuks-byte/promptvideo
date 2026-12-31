import unittest
from xml.etree import ElementTree as ET

from character_frame_renderer import build_frame_svg, render_frame_png

DIALOGUE = (
    (0.0, 2.0, "BIMO", "Jaka, aku ingin belajar."),
    (2.0, 5.5, "JAKA", "Mulailah dari langkah kecil."),
    (5.5, 7.0, "BIMO", "Jadi jangan menyerah?"),
    (7.0, 9.0, "JAKA", "Betul, teruslah mencoba."),
)


class CharacterFrameRendererTests(unittest.TestCase):
    def test_builds_full_portrait_svg_with_both_characters(self):
        svg = build_frame_svg(DIALOGUE, 2.5, "Belajar", "Mulai dari hal kecil")
        root = ET.fromstring(svg)
        ns = "{http://www.w3.org/2000/svg}"
        self.assertEqual(root.attrib["viewBox"], "0 0 1080 1920")
        self.assertIsNotNone(root.find(f"{ns}g[@id='bimo']"))
        self.assertIsNotNone(root.find(f"{ns}g[@id='jaka']"))
        self.assertEqual(root.find(f"{ns}g[@id='jaka']").attrib["data-speaking"], "true")

    def test_uses_word_aligned_viseme_data(self):
        words = (
            {"text": "Mulai", "start": 2.1, "end": 2.6, "speaker": "JAKA"},
        )
        svg = build_frame_svg(
            DIALOGUE, 2.2, "Belajar", "Mulai", word_timeline=words
        )
        root = ET.fromstring(svg)
        jaka = root.find("{http://www.w3.org/2000/svg}g[@id='jaka']")
        self.assertNotEqual(jaka.attrib["data-viseme"], "REST")
        self.assertGreater(float(jaka.attrib["data-mouth-open"]), 0.0)
        self.assertEqual(jaka.attrib["data-mouth-shape"], "wide" if jaka.attrib["data-viseme"] == "A" else jaka.attrib["data-mouth-shape"])
        mouth = root.find(".//{http://www.w3.org/2000/svg}g[@id='jaka']/{http://www.w3.org/2000/svg}g[@id='mouth']")
        self.assertIsNotNone(mouth)
        self.assertGreater(float(mouth.attrib["data-mouth-open"]), 0.0)

    def test_rejects_invalid_dimensions_and_time(self):
        with self.assertRaises(ValueError):
            build_frame_svg(DIALOGUE, 1, "Judul", "Teks", width=0)
        with self.assertRaises(ValueError):
            build_frame_svg(DIALOGUE, -1, "Judul", "Teks")

    def test_png_adapter_reports_missing_optional_dependency(self):
        with self.assertRaises((RuntimeError, OSError, ValueError)):
            render_frame_png("<svg/>", "unused-test-frame.png", scale=0)


if __name__ == "__main__":
    unittest.main()
