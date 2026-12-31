"""Tests for the isolated Nassaurus scene production adapter."""
import json
import pathlib
import unittest

from nassaurus.adapters.scene_production_adapter import (
    SceneProductionAdapterError,
    compile_scene_production,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class SceneProductionAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.brief = load_json(ROOT / "nassaurus/projects/halo_aku_datang/production_brief.json")
        cls.catalog = load_json(ROOT / "nassaurus/config/character_catalog.json")
        names = ["idle", "wave", "walk", "jump", "victory"]
        durations = {"idle": 3.0, "wave": 1.6, "walk": 1.0, "jump": 1.2, "victory": 1.4}
        cls.compatibility = {
            "valid": True,
            "clips": [
                {
                    "animation_clip_id": {
                        "idle": "Idle", "wave": "Wave", "walk": "Walk",
                        "jump": "Jump", "victory": "Victory",
                    }[name],
                    "animation_index": index,
                    "duration_seconds": durations[name],
                    "valid": True,
                    "tracks": [],
                }
                for index, name in enumerate(names)
            ],
        }

    def compile(self, brief=None, compatibility=None):
        return compile_scene_production(
            brief or self.brief,
            compatibility or self.compatibility,
            self.catalog,
            environ={},
        )

    def test_compiles_four_separate_scene_voice_manifests(self):
        result = self.compile()
        self.assertEqual(len(result["scenes"]), 4)
        for scene in result["scenes"]:
            self.assertEqual(scene["voice_manifest"]["provider"], "edge_tts")
            self.assertFalse(scene["voice_manifest"]["music"])
            self.assertEqual(len(scene["voice_manifest"]["turns"]), 1)
            self.assertEqual(scene["voice_manifest"]["turns"][0]["speaker"], "NASSAURUS")
            self.assertEqual(scene["voice_manifest"]["turns"][0]["voice"], "id-ID-ArdiNeural")

    def test_compiles_animation_segments_to_compatible_runtime_bindings(self):
        result = self.compile()
        scenes = {scene["scene_id"]: scene for scene in result["scenes"]}
        first = scenes["scene_01"]["animation_segments"]
        self.assertEqual([item["clip_id"] for item in first], ["idle", "wave"])
        self.assertEqual(first[0]["start_seconds"], 0.0)
        self.assertAlmostEqual(first[0]["end_seconds"], 4.4)
        self.assertEqual(first[1]["start_seconds"], 4.4)
        self.assertAlmostEqual(first[1]["end_seconds"], 6.0)
        self.assertEqual(first[1]["gltf_animation_clip_id"], "Wave")
        self.assertEqual(first[1]["runtime_binding"]["commands"][0]["clip_id"], "Wave")
        self.assertEqual(first[1]["runtime_binding"]["commands"][0]["animation_index"], 1)

        third = scenes["scene_03"]["animation_segments"]
        self.assertEqual([item["clip_id"] for item in third], ["jump", "jump"])
        self.assertAlmostEqual(third[0]["duration_seconds"], 1.2)
        self.assertEqual(third[1]["kind"], "hold_last_pose")
        self.assertAlmostEqual(third[1]["duration_seconds"], 6.8)
        self.assertTrue(third[1]["requires_renderer_pose_clamp"])
        hold_command = third[1]["runtime_binding"]["commands"][0]
        self.assertTrue(hold_command["hold"])
        self.assertEqual(hold_command["clip_id"], "Jump")
        self.assertLess(hold_command["time_seconds"], 1.2)
        self.assertGreater(hold_command["time_seconds"], 1.19)

    def test_output_is_metadata_only_and_does_not_render_or_synthesize(self):
        result = self.compile()
        self.assertTrue(result["metadata_only"])
        self.assertFalse(result["tts_synthesis_performed"])
        self.assertFalse(result["render_performed"])
        self.assertFalse(result["render_requested"])

    def test_rejects_missing_animation_clip(self):
        compatibility = dict(self.compatibility)
        compatibility["clips"] = [
            item for item in self.compatibility["clips"]
            if item["animation_clip_id"] != "Wave"
        ]
        with self.assertRaisesRegex(SceneProductionAdapterError, "wave"):
            self.compile(compatibility=compatibility)

    def test_rejects_scene_gap(self):
        brief = json.loads(json.dumps(self.brief))
        brief["scenes"][1]["start_seconds"] = 7
        with self.assertRaisesRegex(SceneProductionAdapterError, "contiguous"):
            self.compile(brief=brief)


if __name__ == "__main__":
    unittest.main()
