import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from build_character_assets import build_character
from svg_renderer import LAYER_PARTS, render_svg


SVG_NS = "http://www.w3.org/2000/svg"


class SvgRendererTests(unittest.TestCase):
    def test_composes_all_required_layers_in_manifest_order(self):
        with tempfile.TemporaryDirectory() as temp:
            root_dir = Path(temp)
            build_character("BIMO", root_dir)
            svg = render_svg("BIMO", "explaining", 0.4, "encouraging", root_dir)
            root = ET.fromstring(svg)
            groups = [node for node in root if node.tag == f"{{{SVG_NS}}}g"]
            self.assertEqual(len(groups), 16)
            z_values = [int(group.attrib["data-z-index"]) for group in groups]
            self.assertEqual(z_values, sorted(z_values))
            self.assertTrue(all(group.attrib.get("transform", "").startswith("matrix(") for group in groups))

    def test_character_palette_assets_are_used(self):
        with tempfile.TemporaryDirectory() as temp:
            root_dir = Path(temp)
            build_character("BIMO", root_dir)
            build_character("JAKA", root_dir)
            bimo = ET.fromstring(render_svg("BIMO", asset_root=root_dir))
            jaka = ET.fromstring(render_svg("JAKA", asset_root=root_dir))
            bimo_torso = next(g for g in bimo if g.attrib.get("id") == "torso")
            jaka_torso = next(g for g in jaka if g.attrib.get("id") == "torso")
            self.assertNotEqual(ET.tostring(bimo_torso), ET.tostring(jaka_torso))

    def test_missing_required_asset_has_clear_error(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(FileNotFoundError, "required character layer"):
                render_svg("JAKA", asset_root=Path(temp))

    def test_all_manifest_layers_have_rig_mapping(self):
        from character_assets import asset_manifest
        for character in ("BIMO", "JAKA"):
            keys = {layer["key"] for layer in asset_manifest(character)["layers"]}
            self.assertEqual(keys, set(LAYER_PARTS))


if __name__ == "__main__":
    unittest.main()
