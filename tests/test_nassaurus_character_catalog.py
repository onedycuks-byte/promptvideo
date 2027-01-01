import unittest

from nassaurus.core.character_catalog import (
    CharacterCatalogError,
    merge_character_catalog,
    resolve_scene_character,
)


def character(character_id, status="ready"):
    return {
        "character_id": character_id,
        "display_name": character_id,
        "asset_uri": f"characters/{character_id}/character.glb",
        "asset_status": status,
        "joint_count": 24,
        "animation_clips": [
            {"id": "idle", "name": "Idle", "duration_seconds": 1.0}
        ],
    }


class CharacterCatalogTests(unittest.TestCase):
    def test_addition_preserves_existing_characters_and_default(self):
        old = [character("legacy_a"), character("legacy_b")]
        new = [character("nassaurus_rigged_v1")]
        catalog = merge_character_catalog(old, new, "legacy_a")
        self.assertEqual(
            [item["character_id"] for item in catalog["characters"]],
            ["legacy_a", "legacy_b", "nassaurus_rigged_v1"],
        )
        self.assertEqual(catalog["default_character_id"], "legacy_a")

    def test_scene_can_select_additional_character(self):
        catalog = merge_character_catalog(
            [character("legacy_a")], [character("nassaurus_rigged_v1")], "legacy_a"
        )
        self.assertEqual(
            resolve_scene_character("nassaurus_rigged_v1", catalog)["character_id"],
            "nassaurus_rigged_v1",
        )

    def test_unset_scene_uses_existing_default(self):
        catalog = merge_character_catalog(
            [character("legacy_a")], [character("nassaurus_rigged_v1")], "legacy_a"
        )
        self.assertEqual(resolve_scene_character(None, catalog)["character_id"], "legacy_a")

    def test_pending_asset_states_are_not_selectable(self):
        for status in (
            "pending_binary_upload",
            "pending_binary_validation",
            "pending_visual_review",
        ):
            with self.subTest(status=status):
                catalog = merge_character_catalog(
                    [character("legacy_a")],
                    [character("nassaurus_rigged_v1", status)],
                    "legacy_a",
                )
                with self.assertRaisesRegex(CharacterCatalogError, "not ready"):
                    resolve_scene_character("nassaurus_rigged_v1", catalog)

    def test_duplicate_character_id_is_rejected(self):
        with self.assertRaisesRegex(CharacterCatalogError, "duplicate"):
            merge_character_catalog(
                [character("legacy_a")], [character("legacy_a")], "legacy_a"
            )


    def test_non_finite_animation_durations_are_rejected(self):
        for duration in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(duration=duration):
                entry = character("invalid_duration")
                entry["animation_clips"][0]["duration_seconds"] = duration
                with self.assertRaisesRegex(CharacterCatalogError, "duration_seconds"):
                    merge_character_catalog([], [entry], "invalid_duration")

    def test_unsafe_asset_paths_are_rejected(self):
        for asset_uri in ("../outside.glb", "characters\\\\escape.glb", "/absolute.glb", "bad\\x00path.glb"):
            with self.subTest(asset_uri=asset_uri):
                entry = character("unsafe_path")
                entry["asset_uri"] = asset_uri
                with self.assertRaisesRegex(CharacterCatalogError, "asset_uri"):
                    merge_character_catalog([], [entry], "unsafe_path")


if __name__ == "__main__":
    unittest.main()
