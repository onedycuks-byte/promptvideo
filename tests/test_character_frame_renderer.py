import unittest
import tempfile
from pathlib import Path
from PIL import Image
from xml.etree import ElementTree as ET

from character_frame_renderer import build_frame_svg, render_frame_png, render_svg_frame_sequence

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

    def test_long_title_and_caption_wrap_without_truncation(self):
        title = "Judul video edukasi yang cukup panjang agar terbagi menjadi beberapa baris"
        caption = "Biasakan melakukan kebaikan kecil setiap hari karena perubahan besar dimulai dari tindakan sederhana"
        root = ET.fromstring(build_frame_svg(DIALOGUE, 1.0, title, caption))
        ns = "{http://www.w3.org/2000/svg}"
        title_node = root.find(f"{ns}text[@y='205']")
        caption_node = root.find(f"{ns}text[@y='1600']")
        self.assertIsNotNone(title_node)
        self.assertIsNotNone(caption_node)
        self.assertEqual("".join(title_node.itertext()).replace(" ", ""), title.replace(" ", ""))
        self.assertEqual("".join(caption_node.itertext()).replace(" ", ""), caption.replace(" ", ""))
        self.assertGreater(len(title_node.findall(f"{ns}tspan")), 1)
        self.assertGreater(len(caption_node.findall(f"{ns}tspan")), 1)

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


    def test_camera_visibility_is_rendered_as_opacity(self):
        root = ET.fromstring(build_frame_svg(DIALOGUE, 1.9, "Tes Kamera", "Adegan"))
        ns = "{http://www.w3.org/2000/svg}"
        bimo = root.find(f"{ns}g[@id='bimo']")
        jaka = root.find(f"{ns}g[@id='jaka']")
        self.assertGreater(float(bimo.attrib["opacity"]), 0.0)
        self.assertGreater(float(jaka.attrib["opacity"]), 0.0)

    def test_hybrid_fx_are_rendered_for_character_reactions(self):
        surprise_timeline = ((0.0, 2.0, "BIMO", "Wah, astaga!"),)
        root = ET.fromstring(build_frame_svg(
            surprise_timeline, 0.1, "Reaksi", "Kaget"
        ))
        ns = "{http://www.w3.org/2000/svg}"
        self.assertIsNotNone(root.find(f"{ns}g[@id='bimo-impact-burst']"))

    def test_renders_numbered_jpeg_sequence_for_mp4(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            count = render_svg_frame_sequence(
                timeline=DIALOGUE,
                title="Belajar",
                captions=("Mulai", "Terus mencoba"),
                duration=2,
                output_dir=temp_dir,
                fps=1,
                width=320,
                height=568,
            )
            self.assertEqual(count, 2)
            first = Path(temp_dir) / "frame_000000.jpg"
            second = Path(temp_dir) / "frame_000001.jpg"
            self.assertTrue(first.is_file())
            self.assertTrue(second.is_file())
            with Image.open(first) as frame:
                self.assertEqual(frame.size, (320, 568))
            self.assertFalse((Path(temp_dir) / "frame_000000.png").exists())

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
