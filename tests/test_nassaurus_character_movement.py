import unittest
from nassaurus.core.character_movement import (
    CharacterMovementError, plan_character_path, compile_character_movement,
    sample_character_movement,
)

class CharacterMovementTests(unittest.TestCase):
    def test_direct_path_without_obstacles(self):
        path=plan_character_path([0,0],[4,0],grid_step=0.5)
        self.assertEqual(path["waypoints"][0],[0.0,0.0])
        self.assertEqual(path["waypoints"][-1],[4.0,0.0])
        self.assertAlmostEqual(path["length"],4.0)

    def test_routes_around_obstacle(self):
        path=plan_character_path([0,0],[4,0],
            obstacles=[{"id":"barrel","position":[2,0],"radius":0.6}],
            actor_radius=0.3,clearance=0.2,grid_step=0.25)
        self.assertGreater(len(path["waypoints"]),2)
        for point in path["waypoints"]:
            self.assertGreaterEqual(((point[0]-2)**2+point[1]**2)**0.5,1.09)

    def test_timed_sampling_reaches_goal(self):
        path=plan_character_path([0,0],[3,0])
        motion=compile_character_movement(path, duration_seconds=3,start_time=2)
        self.assertEqual(sample_character_movement(motion,2)["position"],[0.0,0.0])
        self.assertEqual(sample_character_movement(motion,5)["position"],[3.0,0.0])
        self.assertAlmostEqual(sample_character_movement(motion,3.5)["progress"],0.5)

    def test_rejects_blocked_start_goal_and_invalid_inputs(self):
        with self.assertRaises(CharacterMovementError):
            plan_character_path([0,0],[3,0],[{"id":"x","position":[0,0],"radius":1}])
        with self.assertRaises(CharacterMovementError):
            plan_character_path([0,0],[3,0],[{"id":"x","position":[3,0],"radius":1}])
        with self.assertRaises(CharacterMovementError):
            plan_character_path([0,0],[3,0],grid_step=0)
        with self.assertRaises(CharacterMovementError):
            compile_character_movement({"waypoints":[[0,0]]},2)

    def test_deterministic_output(self):
        kwargs={"start":[0,0],"goal":[4,1],"obstacles":[{"id":"o","position":[2,0],"radius":0.5}],"grid_step":0.5}
        self.assertEqual(plan_character_path(**kwargs),plan_character_path(**kwargs))

if __name__=="__main__": unittest.main()
