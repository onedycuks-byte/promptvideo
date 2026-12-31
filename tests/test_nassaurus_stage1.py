"""Stage 1 tests: contract safety and renderer-neutral script adaptation."""
import json
import unittest
from pathlib import Path

from nassaurus.adapters.script_adapter import script_to_production_brief
from nassaurus.core.schema import (
    ContractError,
    validate_pipeline_config,
    validate_storyboard,
)

ROOT = Path(__file__).resolve().parents[1]


def load_fixture(name):
    return json.loads((ROOT / "tests" / "fixtures" / name).read_text(encoding="utf-8"))


class PipelineConfigTests(unittest.TestCase):
    def test_default_is_legacy_and_experimental_schedule_is_off(self):
        config = json.loads((ROOT / "nassaurus/config/pipeline.json").read_text(encoding="utf-8"))
        validate_pipeline_config(config)
        self.assertEqual(config["default_mode"], "legacy")
        self.assertEqual(config["production_mode"], "legacy")
        self.assertFalse(config["allow_experimental_scheduled_render"])

    def test_rejects_experimental_production_mode(self):
        config = json.loads((ROOT / "nassaurus/config/pipeline.json").read_text(encoding="utf-8"))
        config["production_mode"] = "nassaurus"
        with self.assertRaises(ContractError):
            validate_pipeline_config(config)


class ScriptAdapterTests(unittest.TestCase):
    def test_single_character_storyboard(self):
        brief = script_to_production_brief(load_fixture("nassaurus_single_character.json"),
                                           character_ids=["BIMO"])
        self.assertEqual(brief["character_ids"], ["BIMO"])
        self.assertTrue(brief["storyboard"]["scenes"])
        self.assertEqual(brief["storyboard"]["scenes"][0]["character_ids"], ["BIMO"])

    def test_two_character_storyboard(self):
        brief = script_to_production_brief(load_fixture("nassaurus_two_character.json"),
                                           character_ids=["BIMO", "JAKA"])
        self.assertEqual(brief["character_ids"], ["BIMO", "JAKA"])
        self.assertTrue(all(s["character_ids"] == ["BIMO", "JAKA"]
                            for s in brief["storyboard"]["scenes"]))

    def test_narration_only_storyboard(self):
        brief = script_to_production_brief(load_fixture("nassaurus_narration_only.json"))
        self.assertEqual(brief["character_ids"], [])
        self.assertEqual(brief["storyboard"]["scenes"][0]["action"],
                         "environmental_visual_storytelling")

    def test_invalid_scene_character_reference_is_rejected(self):
        with self.assertRaises(ContractError):
            validate_storyboard({
                "title": "Bad",
                "character_ids": ["BIMO"],
                "scenes": [{
                    "id": "scene-1", "start": 0, "end": 2,
                    "visual_description": "test", "dialogue": "",
                    "camera": "medium", "action": "talk",
                    "character_ids": ["UNKNOWN"]
                }]
            })

    def test_empty_script_is_rejected(self):
        with self.assertRaises(ValueError):
            script_to_production_brief({"title": "", "narration": ""})


if __name__ == "__main__":
    unittest.main()
