"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { createAnimationRuntime, AnimationRuntimeAdapterError } = require("../../nassaurus/renderer/animation_runtime_adapter.js");

function fakeThree() {
  const mixers = [];
  class Action {
    constructor(clip) { this.clip = clip; this.time = 0; this.weight = 1; this.enabled = false; this.paused = false; this.playCount = 0; this.stopCount = 0; }
    setEffectiveWeight(value) { this.weight = value; return this; }
    play() { this.playCount += 1; return this; }
    stop() { this.stopCount += 1; return this; }
  }
  class AnimationMixer {
    constructor(root) { this.root = root; this.cache = new Map(); this.updates = []; this.stopped = false; mixers.push(this); }
    clipAction(clip) { if (!this.cache.has(clip)) this.cache.set(clip, new Action(clip)); return this.cache.get(clip); }
    update(delta) { this.updates.push(delta); }
    stopAllAction() { this.stopped = true; }
    uncacheRoot() { this.uncached = true; }
  }
  return { THREE: { AnimationMixer }, mixers };
}
const clips = [{ name: "idle" }, { name: "walk" }];
const frame = (commands) => ({ valid: true, commands });

test("creates mixer and applies two weighted crossfade actions at absolute times", () => {
  const { THREE, mixers } = fakeThree();
  const root = {};
  const runtime = createAnimationRuntime(THREE, { root, animations: clips });
  const result = runtime.applyFrame(frame([
    { animation_index: 0, time_seconds: 1.25, weight: 0.35, duration_seconds: 2 },
    { animation_index: 1, time_seconds: 0.4, weight: 0.65, duration_seconds: 1.5 }
  ]));
  assert.deepEqual(result.active_animation_indices, [0, 1]);
  const mixer = mixers[0];
  assert.equal(mixer.cache.get(clips[0]).time, 1.25);
  assert.equal(mixer.cache.get(clips[0]).weight, 0.35);
  assert.equal(mixer.cache.get(clips[1]).time, 0.4);
  assert.equal(mixer.cache.get(clips[1]).weight, 0.65);
  assert.deepEqual(mixer.updates, [0]);
});

test("reuses clip actions across frames and stops actions no longer requested", () => {
  const { THREE, mixers } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: clips });
  runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0, weight: 1 }]));
  const action = mixers[0].cache.get(clips[0]);
  runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0.5, weight: 0.8 }]));
  assert.equal(mixers[0].cache.size, 1);
  assert.equal(action.playCount, 2);
  runtime.applyFrame(frame([{ animation_index: 1, time_seconds: 0.2, weight: 1 }]));
  assert.equal(action.stopCount, 1);
});

test("fails closed for invalid indices, time, weight, and duplicate clips", () => {
  const { THREE } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: clips });
  assert.throws(() => runtime.applyFrame(frame([{ animation_index: 4, time_seconds: 0, weight: 1 }])), AnimationRuntimeAdapterError);
  assert.throws(() => runtime.applyFrame(frame([{ animation_index: 0, time_seconds: -1, weight: 1 }])), AnimationRuntimeAdapterError);
  assert.throws(() => runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0, weight: 2 }])), AnimationRuntimeAdapterError);
  assert.throws(() => runtime.applyFrame(frame([
    { animation_index: 0, time_seconds: 0, weight: 1 },
    { animation_index: 0, time_seconds: 0.1, weight: 0.5 }
  ])), AnimationRuntimeAdapterError);
});

test("validates frame before changing existing action state", () => {
  const { THREE, mixers } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: clips });
  runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0.2, weight: 1 }]));
  const action = mixers[0].cache.get(clips[0]);
  assert.throws(() => runtime.applyFrame(frame([
    { animation_index: 0, time_seconds: 0.9, weight: 1 },
    { animation_index: 8, time_seconds: 0, weight: 1 }
  ])), AnimationRuntimeAdapterError);
  assert.equal(action.time, 0.2);
});

test("dispose stops and uncaches runtime and rejects later use", () => {
  const { THREE, mixers } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: clips });
  runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0, weight: 1 }]));
  runtime.dispose();
  assert.equal(mixers[0].stopped, true);
  assert.equal(mixers[0].uncached, true);
  assert.throws(() => runtime.applyFrame(frame([])), AnimationRuntimeAdapterError);
});

test("requires Three.js and loaded glTF inputs", () => {
  assert.throws(() => createAnimationRuntime({}, { root: {}, animations: [] }), AnimationRuntimeAdapterError);
  const { THREE } = fakeThree();
  assert.throws(() => createAnimationRuntime(THREE, { root: {} }), AnimationRuntimeAdapterError);
});

test("holds a clip on its final sampled pose without wrapping to the first frame", () => {
  const { THREE, mixers } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: [{ name: "jump", duration: 1.2 }] });
  const result = runtime.applyFrame(frame([
    { animation_index: 0, time_seconds: 1.2, weight: 1, duration_seconds: 1.2, hold: true }
  ]));
  const held = result.held_animation_indices;
  assert.deepEqual(held, [0]);
  const actualAction = [...mixers[0].cache.values()][0];
  assert.equal(actualAction.paused, true);
  assert.ok(actualAction.time < 1.2);
  assert.ok(actualAction.time > 1.19);
  runtime.applyFrame(frame([{ animation_index: 0, time_seconds: 0.2, weight: 1 }]));
  assert.equal(actualAction.paused, false);
});

test("rejects final-pose hold without clip duration before changing existing actions", () => {
  const { THREE, mixers } = fakeThree();
  const runtime = createAnimationRuntime(THREE, { root: {}, animations: [{ name: "jump" }, clips[1]] });
  runtime.applyFrame(frame([{ animation_index: 1, time_seconds: 0.1, weight: 1 }]));
  const existing = mixers[0].cache.get(clips[1]);
  assert.throws(() => runtime.applyFrame(frame([
    { animation_index: 1, time_seconds: 0.3, weight: 1 },
    { animation_index: 0, time_seconds: 1, weight: 1, hold: true }
  ])), AnimationRuntimeAdapterError);
  assert.equal(existing.time, 0.1);
});
