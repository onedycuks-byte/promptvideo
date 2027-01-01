import unittest

from nassaurus.core.character_action_executor_adapter import (
    ActionAdapterBinding, build_action_dispatch_manifest,
)
from nassaurus.core.character_action_runtime_bridge import (
    compile_runtime_dispatch_batch, runtime_dispatch_batch_copy,
)


class CharacterActionRuntimeBridgeTests(unittest.TestCase):
    def manifest(self):
        state = {
            "schema": "nassaurus.character_action_execution_state.v1",
            "updated_at": 12.0,
            "actions": {
                "walk-1": {
                    "status": "queued", "updated_at": 12.0, "actor_id": "maya",
                    "target_actor_id": "rio", "goal_id": "meet", "action_type": "approach",
                    "metadata": {"speed": "slow"},
                },
                "wave-1": {
                    "status": "queued", "updated_at": 12.0, "actor_id": "maya",
                    "target_actor_id": None, "goal_id": "greet", "action_type": "wave",
                    "metadata": {},
                },
            },
        }
        return build_action_dispatch_manifest(state, [
            ActionAdapterBinding("approach", "movement.v1", "locomotion", "approach"),
            ActionAdapterBinding("wave", "gesture.v1", "body", "wave"),
        ])

    def test_compiles_valid_commands_for_runtime(self):
        batch = compile_runtime_dispatch_batch(
            self.manifest(), runtime_id="scene-runtime-1",
            actor_ids=["maya", "rio"], supported_channels=["locomotion", "body"],
        )
        self.assertEqual(batch["command_count"], 2)
        command = batch["commands"][0]
        self.assertEqual(command["runtime_id"], "scene-runtime-1")
        self.assertEqual(command["actor_id"], "maya")
        self.assertEqual(command["target_actor_id"], "rio")
        self.assertEqual(command["payload"]["speed"], "slow")

    def test_rejects_unknown_actor_and_unsupported_channel(self):
        manifest = self.manifest()
        manifest["dispatches"][0]["actor_id"] = "unknown"
        manifest["dispatches"][1]["channel"] = "physics"
        batch = compile_runtime_dispatch_batch(
            manifest, runtime_id="runtime", actor_ids=["maya", "rio"],
            supported_channels=["locomotion", "body"],
        )
        self.assertEqual(batch["rejected_count"], 2)
        self.assertEqual(
            {item["reason"] for item in batch["rejected"]},
            {"actor_not_registered", "channel_not_supported"},
        )

    def test_rejects_unregistered_target_actor(self):
        manifest = self.manifest()
        manifest["dispatches"][0]["target_actor_id"] = "ghost"
        batch = compile_runtime_dispatch_batch(
            manifest, runtime_id="runtime", actor_ids=["maya", "rio"],
            supported_channels=["locomotion", "body"],
        )
        self.assertEqual(batch["rejected"][0]["reason"], "target_actor_not_registered")

    def test_duplicate_dispatch_ids_rejected(self):
        manifest = self.manifest()
        manifest["dispatches"][1]["dispatch_id"] = manifest["dispatches"][0]["dispatch_id"]
        with self.assertRaises(ValueError):
            compile_runtime_dispatch_batch(
                manifest, runtime_id="runtime", actor_ids=["maya", "rio"],
                supported_channels=["locomotion", "body"],
            )

    def test_invalid_runtime_contract_rejected(self):
        with self.assertRaises(ValueError):
            compile_runtime_dispatch_batch(
                self.manifest(), runtime_id="runtime", actor_ids=["maya", "maya"],
                supported_channels=["body"],
            )
        with self.assertRaises(ValueError):
            compile_runtime_dispatch_batch(
                self.manifest(), runtime_id="runtime", actor_ids=["maya"],
                supported_channels=["body", "body"],
            )

    def test_nonqueued_lifecycle_is_not_packaged(self):
        manifest = self.manifest()
        manifest["dispatches"][0]["lifecycle_status"] = "running"
        batch = compile_runtime_dispatch_batch(
            manifest, runtime_id="runtime", actor_ids=["maya", "rio"],
            supported_channels=["locomotion", "body"],
        )
        self.assertEqual(batch["rejected"][0]["reason"], "action_not_dispatchable")

    def test_copy_is_detached(self):
        batch = compile_runtime_dispatch_batch(
            self.manifest(), runtime_id="runtime", actor_ids=["maya", "rio"],
            supported_channels=["locomotion", "body"],
        )
        copied = runtime_dispatch_batch_copy(batch)
        copied["commands"][0]["payload"]["speed"] = "fast"
        self.assertEqual(batch["commands"][0]["payload"]["speed"], "slow")

    def test_bridge_does_not_execute_or_mutate_input(self):
        manifest = self.manifest()
        before = manifest["dispatches"][0]["payload"]["speed"]
        batch = compile_runtime_dispatch_batch(
            manifest, runtime_id="runtime", actor_ids=["maya", "rio"],
            supported_channels=["locomotion", "body"],
        )
        self.assertTrue(batch["execution_required"])
        self.assertEqual(manifest["dispatches"][0]["payload"]["speed"], before)


if __name__ == "__main__":
    unittest.main()
