import unittest

from nassaurus.core.prop_scene import (
    PropScenePlanError, compile_prop_scene, prop_state_at, sample_prop_scene,
)


def fixture():
    return {
        "actors": ["bimo", "jaka"],
        "props": [{"id": "box", "name": "Kotak", "position": [0, 0, 0]}],
        "events": [
            {"id": "take", "prop_id": "box", "action": "attach", "at": 1, "actor_id": "bimo"},
            {"id": "move", "prop_id": "box", "action": "move", "at": 2, "position": [1, 2, 3]},
            {"id": "hide", "prop_id": "box", "action": "hide", "at": 3},
            {"id": "release", "prop_id": "box", "action": "release", "at": 4},
        ],
    }


class PropSceneTests(unittest.TestCase):
    def test_compile_and_order(self):
        result = compile_prop_scene(fixture())
        self.assertEqual([e["id"] for e in result["events"]], ["take", "move", "hide", "release"])
        self.assertEqual(result["duration"], 4.0)

    def test_initial_state(self):
        state = prop_state_at(compile_prop_scene(fixture()), "box", 0)
        self.assertEqual(state["position"], [0.0, 0.0, 0.0])
        self.assertTrue(state["visible"])

    def test_attach_move_hide_release(self):
        compiled = compile_prop_scene(fixture())
        self.assertEqual(prop_state_at(compiled, "box", 1.5)["owner"], "bimo")
        moved = prop_state_at(compiled, "box", 2.5)
        self.assertEqual(moved["position"], [1.0, 2.0, 3.0])
        hidden = prop_state_at(compiled, "box", 3.5)
        self.assertFalse(hidden["visible"])
        self.assertIsNone(prop_state_at(compiled, "box", 4)["owner"])

    def test_same_time_events_are_stable(self):
        data = fixture()
        data["events"] = [
            {"id": "z_hide", "prop_id": "box", "action": "hide", "at": 1},
            {"id": "a_show", "prop_id": "box", "action": "show", "at": 1},
        ]
        state = prop_state_at(compile_prop_scene(data), "box", 1)
        self.assertTrue(state["visible"])

    def test_sample_all_props(self):
        result = sample_prop_scene(compile_prop_scene(fixture()), 2)
        self.assertEqual(len(result["props"]), 1)

    def test_reject_unknown_owner(self):
        data = fixture()
        data["props"][0]["owner"] = "missing"
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)

    def test_reject_invalid_transform(self):
        data = fixture()
        data["props"][0]["scale"] = [1, 0, 1]
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)

    def test_reject_unknown_attach_actor(self):
        data = fixture()
        data["events"][0]["actor_id"] = "missing"
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)

    def test_reject_unknown_prop_and_action(self):
        data = fixture()
        data["events"][0]["prop_id"] = "missing"
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)
        data = fixture()
        data["events"][0]["action"] = "teleport"
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)

    def test_reject_bad_time_and_duplicate_event(self):
        data = fixture()
        data["events"][0]["at"] = -1
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)
        data = fixture()
        data["events"][1]["id"] = data["events"][0]["id"]
        with self.assertRaises(PropScenePlanError):
            compile_prop_scene(data)


if __name__ == "__main__":
    unittest.main()
