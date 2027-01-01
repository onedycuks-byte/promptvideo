import unittest
from nassaurus.core.animation_clip_compatibility import AnimationClipCompatibilityError, validate_animation_clip_compatibility

def document():
    return {"asset": {"version": "2.0"},
        "nodes": [{"name": "Root", "mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0}, "targets": [{"POSITION": 1}]}],
                    "extras": {"targetNames": ["mouth_open"]}}],
        "accessors": [{"type": "SCALAR", "min": [0.0], "max": [1.5]},
                      {"type": "VEC3"}, {"type": "VEC4"}, {"type": "SCALAR"}],
        "animations": [{"name": "walk", "samplers": [{"input": 0, "output": 1}],
                        "channels": [{"sampler": 0, "target": {"node": 0, "path": "translation"}}]}]}

def registry():
    return {"clips": [{"id": "walk_action", "character_id": "rian", "action": "walk",
        "asset_ref": "assets/rian.glb", "animation_clip_id": "walk", "duration_seconds": 1.5}]}

class AnimationClipCompatibilityTests(unittest.TestCase):
    def test_valid_transform_track_and_duration(self):
        r = validate_animation_clip_compatibility(document(), registry(), bone_mapping={"root": 0})
        self.assertTrue(r["valid"]); self.assertEqual(r["clips"][0]["duration_seconds"], 1.5)
    def test_missing_animation_name_rejected(self):
        d = document(); d["animations"][0]["name"] = "other"
        self.assertFalse(validate_animation_clip_compatibility(d, registry())["valid"])
    def test_ambiguous_animation_name_rejected(self):
        d = document(); d["animations"].append(d["animations"][0].copy())
        self.assertFalse(validate_animation_clip_compatibility(d, registry())["valid"])
    def test_invalid_sampler_reference_rejected_by_inspector(self):
        d = document(); d["animations"][0]["channels"][0]["sampler"] = 4
        with self.assertRaises(AnimationClipCompatibilityError): validate_animation_clip_compatibility(d, registry())
    def test_wrong_output_accessor_type(self):
        d = document(); d["animations"][0]["samplers"][0]["output"] = 2
        r = validate_animation_clip_compatibility(d, registry())
        self.assertFalse(r["valid"]); self.assertTrue(any("must be VEC3" in e for e in r["errors"]))
    def test_unmapped_bone_is_strict_by_default(self):
        r = validate_animation_clip_compatibility(document(), registry(), bone_mapping={"head": 2})
        self.assertFalse(r["valid"])
    def test_unmapped_bone_can_be_warning(self):
        r = validate_animation_clip_compatibility(document(), registry(), bone_mapping={"head": 2}, strict_unmapped_tracks=False)
        self.assertTrue(r["valid"]); self.assertTrue(r["warnings"])
    def test_missing_time_bounds_warns(self):
        d = document(); d["accessors"][0] = {"type": "SCALAR"}
        r = validate_animation_clip_compatibility(d, registry())
        self.assertTrue(r["valid"]); self.assertIsNone(r["clips"][0]["duration_seconds"])
    def test_weights_track_checks_mesh_morph_count(self):
        d = document(); d["animations"][0]["samplers"][0]["output"] = 3
        d["animations"][0]["channels"][0]["target"]["path"] = "weights"
        self.assertTrue(validate_animation_clip_compatibility(d, registry(), morph_mapping={"mouth_open": 0})["valid"])
    def test_invalid_mapping_input(self):
        with self.assertRaises(AnimationClipCompatibilityError):
            validate_animation_clip_compatibility(document(), registry(), bone_mapping={"root": True})
    def test_clip_without_animation_id_is_warning(self):
        r = registry(); r["clips"][0].pop("animation_clip_id")
        result = validate_animation_clip_compatibility(document(), r)
        self.assertTrue(result["valid"]); self.assertEqual(result["matched_clip_count"], 0)

if __name__ == "__main__": unittest.main()
