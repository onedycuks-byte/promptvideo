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
            self.assertEqual(len(groups), 18)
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

    def test_viseme_shapes_change_rendered_mouth_geometry(self):
        with tempfile.TemporaryDirectory() as temp:
            root_dir = Path(temp)
            build_character("BIMO", root_dir)
            wide = ET.fromstring(render_svg(
                "BIMO", asset_root=root_dir,
                facial_state={"mouth_shape": "wide", "mouth_open": 0.9},
            ))
            round_mouth = ET.fromstring(render_svg(
                "BIMO", asset_root=root_dir,
                facial_state={"mouth_shape": "round", "mouth_open": 0.9},
            ))
            wide_group = next(node for node in wide if node.attrib.get("id") == "mouth")
            round_group = next(node for node in round_mouth if node.attrib.get("id") == "mouth")
            wide_ellipse = next(node for node in wide_group if node.tag == f"{{{SVG_NS}}}ellipse")
            round_ellipse = next(node for node in round_group if node.tag == f"{{{SVG_NS}}}ellipse")
            self.assertGreater(float(wide_ellipse.attrib["rx"]), float(round_ellipse.attrib["rx"]))
            self.assertNotEqual(wide_ellipse.attrib["ry"], round_ellipse.attrib["ry"])

    def test_smile_viseme_is_rendered_as_a_moving_mouth_not_a_static_line(self):
        with tempfile.TemporaryDirectory() as temp:
            root_dir = Path(temp)
            build_character("BIMO", root_dir)
            root = ET.fromstring(render_svg(
                "BIMO", asset_root=root_dir,
                facial_state={"mouth_shape": "smile", "mouth_open": 0.7},
            ))
            mouth = next(node for node in root if node.attrib.get("id") == "mouth")
            ellipse = next(node for node in mouth if node.tag == f"{{{SVG_NS}}}ellipse")
            self.assertGreater(float(ellipse.attrib["ry"]), 0.0)

    def test_missing_required_asset_has_clear_error(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(FileNotFoundError, "required character layer"):
                render_svg("JAKA", asset_root=Path(temp))

    def test_all_manifest_layers_have_rig_mapping(self):
        from character_assets import asset_manifest
        for character in ("BIMO", "JAKA"):
            keys = {layer["key"] for layer in asset_manifest(character)["layers"]}
            self.assertEqual(keys, set(LAYER_PARTS))


    def test_eye_openness_animates_and_can_be_overridden(self):
        with tempfile.TemporaryDirectory() as temp:
            root_dir = Path(temp)
            build_character("BIMO", root_dir)
            open_root = ET.fromstring(render_svg("BIMO", time_seconds=0.0, asset_root=root_dir))
            closed_root = ET.fromstring(render_svg("BIMO", time_seconds=0.09, asset_root=root_dir))
            forced_root = ET.fromstring(render_svg(
                "BIMO", time_seconds=0.0, asset_root=root_dir,
                facial_state={"eye_open": 0.25},
            ))
            get_eye = lambda root: next(node for node in root if node.attrib.get("id") == "eyes")
            open_eye, closed_eye, forced_eye = map(get_eye, (open_root, closed_root, forced_root))
            self.assertEqual(open_eye.attrib["data-eye-open"], "1.000")
            self.assertEqual(closed_eye.attrib["data-eye-open"], "0.000")
            self.assertEqual(forced_eye.attrib["data-eye-open"], "0.250")
            self.assertIn("scale(1 0.0000)", closed_eye[0].attrib["transform"])


if __name__ == "__main__":
    unittest.main()
