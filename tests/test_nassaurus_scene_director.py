import unittest
from nassaurus.core.scene_director import (
    SceneDirectorError, compile_story_timeline, sample_story_timeline,
    to_production_manifest,
)

class SceneDirectorTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"actors": ["hero", "friend"], "props": ["map"], "scenes": [
            {"id": "s1", "start": 0, "duration": 5, "actors": ["hero"],
             "location": "village", "events": [
                 {"id": "e1", "kind": "camera", "at": 0, "duration": 2},
                 {"id": "e2", "kind": "dialogue", "at": 1, "actor_id": "hero", "ref_id": "u1"}]},
            {"id": "s2", "start": 5, "duration": 4, "actors": ["hero", "friend"],
             "previous_scene_id": "s1", "transition_in": "dissolve",
             "location": "forest", "continuity": {"carry_actor_ids": ["hero"], "carry_prop_ids": ["map"]},
             "events": [{"id": "e3", "kind": "interaction", "at": 0, "duration": 3,
                         "actor_id": "hero", "ref_id": "i1"}]}
        ]}

    def test_compile_global_timeline_and_authored_tie_order(self):
        self.plan["scenes"][0]["events"].append({"id": "e0", "kind": "emotion", "at": 0})
        result = compile_story_timeline(self.plan)
        self.assertEqual(result["duration"], 9)
        self.assertEqual([e["id"] for e in result["events"][:2]], ["e1", "e0"])
        self.assertEqual(result["events"][2]["time"], 1)

    def test_sample_scene_and_events(self):
        result = compile_story_timeline(self.plan)
        sample = sample_story_timeline(result, 6)
        self.assertEqual(sample["scene_id"], "s2")
        self.assertEqual(sample["location"], "forest")
        self.assertEqual(sample["active_events"][0]["id"], "e3")

    def test_gap_has_no_active_scene(self):
        self.plan["scenes"][1]["start"] = 7
        result = compile_story_timeline(self.plan)
        self.assertIsNone(sample_story_timeline(result, 6)["scene_id"])

    def test_rejects_wrong_previous_scene(self):
        self.plan["scenes"][1]["previous_scene_id"] = "missing"
        with self.assertRaises(SceneDirectorError):
            compile_story_timeline(self.plan)

    def test_rejects_overlap(self):
        self.plan["scenes"][1]["start"] = 4
        with self.assertRaises(SceneDirectorError):
            compile_story_timeline(self.plan)

    def test_rejects_bad_event_bounds_and_actor(self):
        self.plan["scenes"][0]["events"] = [{"id": "bad", "kind": "camera", "at": 4, "duration": 2}]
        with self.assertRaises(SceneDirectorError):
            compile_story_timeline(self.plan)
        self.plan["scenes"][0]["events"] = [{"id": "bad", "kind": "dialogue", "at": 1, "actor_id": "ghost"}]
        with self.assertRaises(SceneDirectorError):
            compile_story_timeline(self.plan)

    def test_rejects_unknown_carry_prop(self):
        self.plan["scenes"][1]["continuity"] = {"carry_prop_ids": ["sword"]}
        with self.assertRaises(SceneDirectorError):
            compile_story_timeline(self.plan)

    def test_manifest_is_renderer_neutral(self):
        result = compile_story_timeline(self.plan)
        manifest = to_production_manifest(result)
        self.assertEqual(manifest["schema"], "nassaurus.scene-timeline.v1")
        self.assertEqual(len(manifest["scenes"]), 2)
        self.assertNotIn("render", manifest)

if __name__ == "__main__":
    unittest.main()
