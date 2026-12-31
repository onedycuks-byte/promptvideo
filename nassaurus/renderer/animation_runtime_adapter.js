"use strict";

/**
 * Stage 6M: isolated Three.js AnimationMixer adapter.
 * Consumes Stage 6L declarative commands; never imports or mutates production code.
 */
class AnimationRuntimeAdapterError extends Error {
  constructor(message) { super(message); this.name = "AnimationRuntimeAdapterError"; }
}

function finiteNumber(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function createAnimationRuntime(THREE, options = {}) {
  if (!THREE || typeof THREE.AnimationMixer !== "function") {
    throw new AnimationRuntimeAdapterError("THREE.AnimationMixer is required");
  }
  const root = options.root;
  const animations = options.animations;
  if (!root || !Array.isArray(animations)) {
    throw new AnimationRuntimeAdapterError("root and loaded glTF animations are required");
  }
  const mixer = new THREE.AnimationMixer(root);
  const actions = new Map();
  let disposed = false;

  function ensureActive() {
    if (disposed) throw new AnimationRuntimeAdapterError("runtime has been disposed");
  }

  function applyFrame(binding) {
    ensureActive();
    if (!binding || binding.valid !== true || !Array.isArray(binding.commands)) {
      throw new AnimationRuntimeAdapterError("a valid Stage 6L binding with commands is required");
    }

    const requested = new Map();
    for (let i = 0; i < binding.commands.length; i += 1) {
      const command = binding.commands[i];
      if (!command || !Number.isInteger(command.animation_index) ||
          command.animation_index < 0 || command.animation_index >= animations.length) {
        throw new AnimationRuntimeAdapterError(`commands[${i}].animation_index is outside loaded glTF animations`);
      }
      if (!finiteNumber(command.time_seconds) || command.time_seconds < 0 ||
          !finiteNumber(command.weight) || command.weight < 0 || command.weight > 1 ||
          (command.hold != null && typeof command.hold !== "boolean")) {
        throw new AnimationRuntimeAdapterError(`commands[${i}] has invalid time_seconds, weight, or hold flag`);
      }
      if (requested.has(command.animation_index)) {
        throw new AnimationRuntimeAdapterError(`animation index ${command.animation_index} occurs more than once in a frame`);
      }
      requested.set(command.animation_index, command);
    }

    // Validate the complete frame before mutating any AnimationAction.
    for (const [index, command] of requested) {
      const clip = animations[index];
      if (!clip || typeof clip !== "object") {
        throw new AnimationRuntimeAdapterError(`loaded animation ${index} is invalid`);
      }
      if (command.duration_seconds != null &&
          (!finiteNumber(command.duration_seconds) || command.duration_seconds <= 0)) {
        throw new AnimationRuntimeAdapterError(`animation ${index} has invalid duration_seconds`);
      }
      if (command.hold === true &&
          !(finiteNumber(clip.duration) && clip.duration > 0) &&
          !(finiteNumber(command.duration_seconds) && command.duration_seconds > 0)) {
        throw new AnimationRuntimeAdapterError(`animation ${index} cannot hold its final pose without a valid clip duration`);
      }
    }

    for (const [index, action] of actions) {
      if (!requested.has(index)) {
        action.stop();
        actions.delete(index);
      }
    }

    for (const [index, command] of requested) {
      let action = actions.get(index);
      if (!action) {
        action = mixer.clipAction(animations[index], root);
        if (!action || typeof action.play !== "function" ||
            typeof action.stop !== "function" ||
            typeof action.setEffectiveWeight !== "function") {
          throw new AnimationRuntimeAdapterError(`Three.js did not create a usable action for animation ${index}`);
        }
        actions.set(index, action);
      }
      action.enabled = true;
      action.paused = false;
      const clipDuration = finiteNumber(animations[index].duration) && animations[index].duration > 0
        ? animations[index].duration
        : command.duration_seconds;
      if (command.hold === true) {
        if (!finiteNumber(clipDuration) || clipDuration <= 0) {
          throw new AnimationRuntimeAdapterError(`animation ${index} cannot hold its final pose without a valid clip duration`);
        }
        // Avoid exact duration: Three.js Repeat/LoopOnce time wrapping can
        // otherwise return to the first keyframe at the clip boundary.
        const epsilon = Math.min(1e-4, clipDuration / 1000);
        action.time = Math.max(0, Math.min(command.time_seconds, clipDuration - epsilon));
      } else {
        action.time = command.time_seconds;
      }
      action.setEffectiveWeight(command.weight);
      action.play();
      action.paused = command.hold === true;
    }

    // Commands contain absolute timeline time, so update(0) applies the pose
    // without advancing clips a second time.
    mixer.update(0);
    return {
      active_animation_indices: Array.from(requested.keys()),
      active_action_count: actions.size,
      held_animation_indices: Array.from(requested.entries())
        .filter(([, command]) => command.hold === true)
        .map(([index]) => index),
      applied_at_absolute_time: true
    };
  }

  function dispose() {
    if (disposed) return;
    for (const action of actions.values()) action.stop();
    actions.clear();
    if (typeof mixer.stopAllAction === "function") mixer.stopAllAction();
    if (typeof mixer.uncacheRoot === "function") mixer.uncacheRoot(root);
    disposed = true;
  }

  return { mixer, applyFrame, dispose };
}

const NassaurusAnimationRuntime = { AnimationRuntimeAdapterError, createAnimationRuntime };
if (typeof module !== "undefined" && module.exports) module.exports = NassaurusAnimationRuntime;
if (typeof globalThis !== "undefined") globalThis.NassaurusAnimationRuntime = NassaurusAnimationRuntime;
