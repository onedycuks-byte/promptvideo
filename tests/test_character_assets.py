import unittest

from character_assets import asset_manifest, validate_manifest


class CharacterAssetManifestTests(unittest.TestCase):
    def test_bimo_and_jaka_have_separate_asset_folders(self):
        bimo = asset_manifest("Bimo")
        jaka = asset_manifest("Jaka")
        self.assertNotEqual(bimo["folder"], jaka["folder"])
        self.assertNotEqual(bimo["palette"]["shirt"], jaka["palette"]["shirt"])

    def test_manifest_is_valid_and_sorted_back_to_front(self):
        for name in ("BIMO", "JAKA"):
            manifest = asset_manifest(name)
            self.assertEqual(validate_manifest(manifest), ())
            z_values = [layer["z_index"] for layer in manifest["layers"]]
            self.assertEqual(z_values, sorted(z_values))

    def test_manifest_contains_separate_face_layers(self):
        keys = {layer["key"] for layer in asset_manifest("BIMO")["layers"]}
        self.assertTrue({"eyes", "eyebrows", "mouth", "hair", "head_base"}.issubset(keys))

    def test_unknown_character_is_rejected(self):
        with self.assertRaises(KeyError):
            asset_manifest("UNKNOWN")

    def test_out_of_canvas_pivot_is_detected(self):
        manifest = asset_manifest("BIMO")
        manifest["layers"][0]["pivot"]["x"] = 1200
        self.assertIn("left_leg_back: pivot outside canvas", validate_manifest(manifest))


if __name__ == "__main__":
    unittest.main()
