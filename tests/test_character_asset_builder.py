import unittest
from xml.etree import ElementTree as ET

from character_assets import asset_manifest
from build_character_assets import layer_markup, svg_document


class CharacterAssetBuilderTests(unittest.TestCase):
    def test_every_manifest_layer_has_vector_markup(self):
        for name in ("BIMO", "JAKA"):
            manifest = asset_manifest(name)
            for layer in manifest["layers"]:
                markup = layer_markup(layer["key"], manifest["palette"])
                self.assertTrue(markup.startswith("<"))
                root = ET.fromstring(svg_document(layer["key"], manifest["palette"]))
                self.assertEqual(root.tag, "{http://www.w3.org/2000/svg}svg")

    def test_svg_has_transparent_canvas_and_correct_dimensions(self):
        root = ET.fromstring(svg_document("head_base", asset_manifest("BIMO")["palette"]))
        self.assertEqual(root.attrib["viewBox"], "0 0 1000 1000")
        self.assertEqual(root.attrib["width"], "1000")
        self.assertEqual(root.attrib["height"], "1000")
        self.assertIsNone(root.attrib.get("style"))

    def test_character_shirt_colors_are_distinct(self):
        bimo = svg_document("torso", asset_manifest("BIMO")["palette"])
        jaka = svg_document("torso", asset_manifest("JAKA")["palette"])
        self.assertNotEqual(bimo, jaka)


if __name__ == "__main__":
    unittest.main()
