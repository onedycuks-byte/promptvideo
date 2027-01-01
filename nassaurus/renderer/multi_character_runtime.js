"use strict";

/**
 * Stage 6N: isolated multi-actor GLB runtime.
 * Each actor owns a separately loaded root and AnimationMixer. No production
 * entry point is changed; callers opt in by constructing this runtime.
 */
class MultiCharacterRuntimeError extends Error {
  constructor(message) { super(message); this.name = "MultiCharacterRuntimeError"; }
}

function createMultiCharacterRuntime(THREE, options = {}) {
  if (!THREE || typeof THREE.AnimationMixer !== "function") {
    throw new MultiCharacterRuntimeError("THREE.AnimationMixer is required");
  }
  const scene = options.scene;
  const loader = options.loader;
  if (!scene || typeof scene.add !== "function" || typeof scene.remove !== "function") {
    throw new MultiCharacterRuntimeError("scene.add and scene.remove are required");
  }
  if (!loader || typeof loader.loadAsync !== "function") {
    throw new MultiCharacterRuntimeError("loader.loadAsync is required");
  }
  const actors = new Map();
  let disposed = false;

  function ensureActive() {
    if (disposed) throw new MultiCharacterRuntimeError("runtime has been disposed");
  }

  async function addActor(actorId, character, actorOptions = {}) {
    ensureActive();
    if (typeof actorId !== "string" || !actorId.trim()) {
      throw new MultiCharacterRuntimeError("actorId must be a non-empty string");
    }
    if (actors.has(actorId)) {
      throw new MultiCharacterRuntimeError("actor already exists: " + actorId);
    }
    if (!character || character.asset_status !== "ready" ||
        typeof character.asset_uri !== "string" || !character.asset_uri.trim()) {
      throw new MultiCharacterRuntimeError("a ready character with asset_uri is required");
    }
    if (!Array.isArray(character.animation_clips)) {
      throw new MultiCharacterRuntimeError("character.animation_clips must be an array");
    }
    const url = typeof actorOptions.resolveAssetUrl === "function"
      ? actorOptions.resolveAssetUrl(character.asset_uri)
      : character.asset_uri;
    if (typeof url !== "string" || !url.trim()) {
      throw new MultiCharacterRuntimeError("resolved asset URL must be a non-empty string");
    }

    const gltf = await loader.loadAsync(url);
    ensureActive();
    if (!gltf || !gltf.scene || !Array.isArray(gltf.animations)) {
      throw new MultiCharacterRuntimeError("GLTF loader returned an invalid scene or animations");
    }
    const clipsByName = new Map();
    for (const clip of gltf.animations) {
      if (!clip || typeof clip.name !== "string" || !clip.name.trim() ||
          clipsByName.has(clip.name)) {
        throw new MultiCharacterRuntimeError("loaded GLB contains missing or duplicate animation names");
      }
      clipsByName.set(clip.name, clip);
    }
    const declared = new Map();
    for (const clip of character.animation_clips) {
      if (!clip || typeof clip.id !== "string" || !clip.id.trim() ||
          typeof clip.name !== "string" || !clip.name.trim() || declared.has(clip.id)) {
        throw new MultiCharacterRuntimeError("character has invalid or duplicate declared clip IDs");
      }
      const loaded = clipsByName.get(clip.name);
      if (!loaded) {
        throw new MultiCharacterRuntimeError("declared clip is missing from loaded GLB: " + clip.name);
      }
      declared.set(clip.id, { metadata: clip, loaded });
    }
    if (actors.has(actorId) || disposed) {
      throw new MultiCharacterRuntimeError("actor was added concurrently or runtime disposed: " + actorId);
    }
    const mixer = new THREE.AnimationMixer(gltf.scene);
    const record = {
      actorId,
      characterId: character.character_id,
      assetUri: character.asset_uri,
      root: gltf.scene,
      mixer,
      clips: declared,
      actions: new Map(),
      activeClipId: null
    };
    try {
      scene.add(gltf.scene);
      actors.set(actorId, record);
    } catch (error) {
      if (typeof mixer.stopAllAction === "function") mixer.stopAllAction();
      throw error;
    }
    return {
      actor_id: actorId,
      character_id: character.character_id,
      animation_clip_count: declared.size
    };
  }

  function play(actorId, clipId, playOptions = {}) {
    ensureActive();
    const record = actors.get(actorId);
    if (!record) throw new MultiCharacterRuntimeError("unknown actor: " + actorId);
    const clipEntry = record.clips.get(clipId) ||
      Array.from(record.clips.values()).find(item => item.metadata.name === clipId);
    if (!clipEntry) {
      throw new MultiCharacterRuntimeError("clip is not available on actor " + actorId + ": " + clipId);
    }
    const weight = playOptions.weight == null ? 1 : playOptions.weight;
    const fadeSeconds = playOptions.fade_seconds == null ? 0 : playOptions.fade_seconds;
    if (typeof weight !== "number" || !Number.isFinite(weight) || weight < 0 || weight > 1 ||
        typeof fadeSeconds !== "number" || !Number.isFinite(fadeSeconds) || fadeSeconds < 0) {
      throw new MultiCharacterRuntimeError("weight and fade_seconds must be valid non-negative numbers");
    }
    for (const [id, action] of record.actions) {
      if (id !== clipEntry.metadata.id) {
        if (fadeSeconds > 0 && typeof action.fadeOut === "function") action.fadeOut(fadeSeconds);
        else action.stop();
      }
    }
    let action = record.actions.get(clipEntry.metadata.id);
    if (!action) {
      action = record.mixer.clipAction(clipEntry.loaded, record.root);
      if (!action || typeof action.play !== "function" ||
          typeof action.setEffectiveWeight !== "function") {
        throw new MultiCharacterRuntimeError("Three.js could not create an animation action");
      }
      record.actions.set(clipEntry.metadata.id, action);
    }
    if (typeof action.reset === "function") action.reset();
    if (fadeSeconds > 0 && typeof action.fadeIn === "function") action.fadeIn(fadeSeconds);
    action.setEffectiveWeight(weight);
    action.play();
    record.activeClipId = clipEntry.metadata.id;
    return { actor_id: actorId, character_id: record.characterId,
      clip_id: clipEntry.metadata.id, clip_name: clipEntry.metadata.name };
  }

  function update(deltaSeconds) {
    ensureActive();
    if (typeof deltaSeconds !== "number" || !Number.isFinite(deltaSeconds) || deltaSeconds < 0) {
      throw new MultiCharacterRuntimeError("deltaSeconds must be a finite non-negative number");
    }
    for (const record of actors.values()) record.mixer.update(deltaSeconds);
    return { updated_actor_count: actors.size, delta_seconds: deltaSeconds };
  }

  function removeActor(actorId) {
    ensureActive();
    const record = actors.get(actorId);
    if (!record) return false;
    for (const action of record.actions.values()) action.stop();
    record.actions.clear();
    if (typeof record.mixer.stopAllAction === "function") record.mixer.stopAllAction();
    if (typeof record.mixer.uncacheRoot === "function") record.mixer.uncacheRoot(record.root);
    scene.remove(record.root);
    actors.delete(actorId);
    return true;
  }

  function getActor(actorId) {
    const record = actors.get(actorId);
    if (!record) return null;
    return {
      actor_id: record.actorId,
      character_id: record.characterId,
      asset_uri: record.assetUri,
      active_clip_id: record.activeClipId,
      available_clip_ids: Array.from(record.clips.keys())
    };
  }

  function dispose() {
    if (disposed) return;
    for (const actorId of Array.from(actors.keys())) removeActor(actorId);
    disposed = true;
  }

  return { addActor, play, update, removeActor, getActor, dispose };
}

const NassaurusMultiCharacterRuntime = {
  MultiCharacterRuntimeError,
  createMultiCharacterRuntime
};
if (typeof module !== "undefined" && module.exports) module.exports = NassaurusMultiCharacterRuntime;
if (typeof globalThis !== "undefined") globalThis.NassaurusMultiCharacterRuntime = NassaurusMultiCharacterRuntime;
