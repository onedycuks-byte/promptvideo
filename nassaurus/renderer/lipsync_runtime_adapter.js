"use strict";

/** Stage 6S: absolute-time viseme-to-morph runtime binding. */
class LipSyncRuntimeError extends Error {
  constructor(message) { super(message); this.name = "LipSyncRuntimeError"; }
}
function finite(value) { return typeof value === "number" && Number.isFinite(value); }
function clamp(value) { return Math.max(0, Math.min(1, value)); }

function createLipSyncRuntime(mesh, options = {}) {
  if (!mesh || !Array.isArray(mesh.morphTargetInfluences) ||
      !mesh.morphTargetDictionary || typeof mesh.morphTargetDictionary !== "object") {
    throw new LipSyncRuntimeError("a loaded morph-capable Three.js mesh is required");
  }
  const timeline = options.timeline;
  const mapping = options.mapping;
  const speaker = options.speaker || "";
  if (!Array.isArray(timeline)) throw new LipSyncRuntimeError("timeline must be an array");
  if (!mapping || typeof mapping !== "object" || Array.isArray(mapping)) {
    throw new LipSyncRuntimeError("mapping must be an object");
  }
  const resolved = new Map();
  const controlled = new Set();
  for (const [symbol, targets] of Object.entries(mapping)) {
    if (!symbol || !targets || typeof targets !== "object" || Array.isArray(targets)) {
      throw new LipSyncRuntimeError("each viseme mapping must contain named morph weights");
    }
    const values = new Map();
    for (const [name, scale] of Object.entries(targets)) {
      const index = mesh.morphTargetDictionary[name];
      if (!Number.isInteger(index) || index < 0 || index >= mesh.morphTargetInfluences.length) {
        throw new LipSyncRuntimeError(`morph target "${name}" is not present on the mesh`);
      }
      let descriptor;
      if (finite(scale)) {
        if (scale < 0 || scale > 1) {
          throw new LipSyncRuntimeError(`mapping weight for "${name}" must be between 0 and 1`);
        }
        descriptor = { mode: "scaled", value: scale };
      } else if (scale && typeof scale === "object" && !Array.isArray(scale) &&
          (scale.mode === "absolute" || scale.mode === "scaled") &&
          finite(scale.value) && scale.value >= 0 && scale.value <= 1) {
        descriptor = { mode: scale.mode, value: scale.value };
      } else {
        throw new LipSyncRuntimeError(`mapping weight for "${name}" must be a number or valid weight descriptor`);
      }
      values.set(index, descriptor);
      controlled.add(index);
    }
    resolved.set(symbol, values);
  }
  let previousStart = -1;
  const normalized = timeline.map((item, index) => {
    if (!item || typeof item !== "object" || typeof item.symbol !== "string" ||
        !finite(item.start) || !finite(item.end) || item.start < 0 ||
        item.end <= item.start || item.start < previousStart ||
        !finite(item.mouth_open) || item.mouth_open < 0 || item.mouth_open > 1) {
      throw new LipSyncRuntimeError(`timeline[${index}] has invalid symbol or time/weight values`);
    }
    previousStart = item.start;
    return item;
  });
  let disposed = false;

  function applyAt(timeSeconds) {
    if (disposed) throw new LipSyncRuntimeError("runtime has been disposed");
    if (!finite(timeSeconds) || timeSeconds < 0) {
      throw new LipSyncRuntimeError("timeSeconds must be finite and non-negative");
    }
    let active = null;
    for (const item of normalized) {
      if (item.start > timeSeconds) break;
      if (item.start <= timeSeconds && timeSeconds < item.end &&
          (!speaker || !item.speaker || item.speaker === speaker)) active = item;
    }
    for (const index of controlled) mesh.morphTargetInfluences[index] = 0;
    if (active) {
      const targets = resolved.get(active.symbol);
      if (targets) {
        for (const [index, descriptor] of targets) {
          mesh.morphTargetInfluences[index] = descriptor.mode === "absolute"
            ? descriptor.value : clamp(active.mouth_open * descriptor.value);
        }
      }
    }
    return {
      active: Boolean(active),
      symbol: active ? active.symbol : "REST",
      mouth_open: active ? active.mouth_open : 0,
      time_seconds: timeSeconds
    };
  }

  function dispose() {
    if (disposed) return;
    for (const index of controlled) mesh.morphTargetInfluences[index] = 0;
    disposed = true;
  }
  return { applyAt, dispose };
}

const NassaurusLipSyncRuntime = { LipSyncRuntimeError, createLipSyncRuntime };
if (typeof module !== "undefined" && module.exports) module.exports = NassaurusLipSyncRuntime;
if (typeof globalThis !== "undefined") globalThis.NassaurusLipSyncRuntime = NassaurusLipSyncRuntime;
