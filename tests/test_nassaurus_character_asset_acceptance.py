import tempfile
import unittest
from pathlib import Path

from nassaurus.qa.character_asset_acceptance import audit_character_assets


class CharacterAssetAcceptanceTests(unittest.TestCase):
    def test_missing_assets_are_reported_not_assumed_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = audit_character_assets(tmp)
        self.assertEqual(report["production_3d_character_assets"], "NOT_FOUND")
        self.assertFalse(report["ready_for_real_character_3d_validation"])
        self.assertEqual({x["status"] for x in report["characters"]}, {"MISSING_2D_ASSETS"})

    def test_existing_required_svg_layers_are_counted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("bimo", "jaka"):
                folder = root / "assets" / "characters" / name
                folder.mkdir(parents=True)
                for filename in ("left_leg_back.svg", "right_leg_back.svg"):
                    (folder / filename).write_text("<svg/>", encoding="utf-8")
            report = audit_character_assets(root)
        bimo = next(x for x in report["characters"] if x["character_id"] == "BIMO")
        self.assertEqual(bimo["required_layers_present"], 2)
        self.assertEqual(bimo["status"], "MISSING_2D_ASSETS")

    def test_model_files_are_discovered_but_not_called_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "assets" / "characters" / "bimo"
            folder.mkdir(parents=True)
            (folder / "bimo.glb").write_bytes(b"not a real glb")
            report = audit_character_assets(root)
        self.assertEqual(report["production_3d_character_assets"], "PRESENT")
        self.assertIn("assets/characters/bimo/bimo.glb", report["repository_3d_models"])
        self.assertTrue(report["ready_for_real_character_3d_validation"])


if __name__ == "__main__":
    unittest.main()
