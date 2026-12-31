import unittest

from nassaurus.core.animation_state import AnimationStateMachine, StateSpec


def machine():
    return AnimationStateMachine([
        StateSpec("idle", "idle_clip", priority=0, allowed_next=("walk", "talk", "wave")),
        StateSpec("walk", "walk_clip", priority=1, allowed_next=("idle", "talk")),
        StateSpec("talk", "talk_clip", priority=2, allowed_next=("idle", "walk")),
        StateSpec("wave", "wave_clip", priority=3, loop=False, duration_seconds=0.8, interruptible=False),
    ], "idle")


class AnimationStateTests(unittest.TestCase):
    def test_initial_state_and_clip(self):
        snap = machine().snapshot()
        self.assertEqual(snap["current_state"], "idle")
        self.assertEqual(snap["layers"][0]["clip_id"], "idle_clip")

    def test_crossfade_weights_reach_one(self):
        m = machine()
        self.assertTrue(m.request("walk", 1.0))
        snap = m.update(0.25)
        self.assertAlmostEqual(snap["layers"][0]["weight"], 0.75)
        self.assertAlmostEqual(snap["layers"][1]["weight"], 0.25)
        snap = m.update(0.75)
        self.assertEqual(len(snap["layers"]), 1)
        self.assertEqual(snap["current_state"], "walk")

    def test_priority_blocks_lower_priority_request(self):
        m = machine()
        m.request("talk", 0)
        self.assertFalse(m.request("idle", 0))

    def test_allowed_transition_is_enforced(self):
        m = machine()
        m.request("wave", 0)
        self.assertFalse(m.request("walk", 0))

    def test_force_overrides_transition_rules(self):
        m = machine()
        m.request("wave", 0)
        self.assertTrue(m.request("idle", 0, force=True))
        self.assertEqual(m.snapshot()["current_state"], "idle")

    def test_unknown_state_and_negative_fade_rejected(self):
        m = machine()
        with self.assertRaises(ValueError):
            m.request("run")
        with self.assertRaises(ValueError):
            m.request("walk", -0.1)

    def test_negative_delta_rejected(self):
        with self.assertRaises(ValueError):
            machine().update(-0.01)

    def test_non_looping_clip_is_reported(self):
        m = machine()
        m.request("wave", 0)
        self.assertTrue(m.update(0.01)["clip_finished"])


if __name__ == "__main__":
    unittest.main()
