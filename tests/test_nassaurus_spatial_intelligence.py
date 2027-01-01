import unittest
from nassaurus.core.spatial_intelligence import (
    SpatialIntelligenceError, analyze_actor_spacing, build_character_formation,
    validate_formation_clearance,
)

class SpatialIntelligenceTests(unittest.TestCase):
    def test_detects_overlap_and_nearest_neighbors(self):
        report = analyze_actor_spacing([
            {"actor_id":"a", "position":[0,0,0], "radius":1},
            {"actor_id":"b", "position":[1,0,0], "radius":1},
            {"actor_id":"c", "position":[5,0,0], "radius":0.5},
        ])
        self.assertEqual(report["collision_count"], 1)
        self.assertTrue(report["pairs"][0]["collision"])
        self.assertEqual(report["nearest_neighbors"]["a"]["actor_id"], "b")

    def test_line_formation_is_centered_and_clear(self):
        result = build_character_formation(["a","b","c"], "line", spacing=2)
        self.assertEqual(result["placements"][0]["position"], [-2.0,0.0,0.0])
        self.assertEqual(result["placements"][2]["position"], [2.0,0.0,0.0])
        self.assertTrue(result["is_clear"])

    def test_circle_formation_uses_requested_neighbor_spacing(self):
        result = build_character_formation(["a","b","c","d"], "circle", spacing=2)
        points = [x["position"] for x in result["placements"]]
        self.assertAlmostEqual(((points[0][0]-points[1][0])**2 + (points[0][2]-points[1][2])**2)**0.5, 2)

    def test_grid_formation_and_empty_input(self):
        result = build_character_formation(["a","b","c","d","e"], "grid", spacing=3, columns=2)
        self.assertEqual(len(result["placements"]), 5)
        self.assertEqual(build_character_formation([], "grid")["placements"], [])

    def test_rejects_too_small_spacing_and_bad_inputs(self):
        with self.assertRaises(SpatialIntelligenceError):
            build_character_formation(["a","b"], spacing=0.5, radii={"a":1,"b":1})
        with self.assertRaises(SpatialIntelligenceError):
            analyze_actor_spacing([{"actor_id":"a","position":[0,float("nan"),0]}])
        with self.assertRaises(SpatialIntelligenceError):
            build_character_formation(["a","a"])

    def test_clearance_validation_respects_padding(self):
        result = validate_formation_clearance([
            {"actor_id":"a","position":[0,0,0],"radius":0.5},
            {"actor_id":"b","position":[1.1,0,0],"radius":0.5},
        ], padding=0.2)
        self.assertFalse(result["is_clear"])
        self.assertEqual(result["collision_count"], 1)

if __name__ == "__main__":
    unittest.main()
