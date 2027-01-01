"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { createLipSyncRuntime, LipSyncRuntimeError } = require("../../nassaurus/renderer/lipsync_runtime_adapter.js");

function mesh() {
  return { morphTargetDictionary: { JawOpen: 0, MouthWide: 1, LipClose: 2 },
    morphTargetInfluences: [0, 0, 0] };
}
const timeline = [
  { symbol: "A", start: 0, end: 0.2, mouth_open: 0.9, speaker: "BIMO" },
  { symbol: "MBP", start: 0.2, end: 0.4, mouth_open: 0, speaker: "BIMO" },
  { symbol: "O", start: 0.5, end: 0.8, mouth_open: 0.7, speaker: "JAKA" }
];
const mapping = { A: { JawOpen: 1, MouthWide: 0.8 }, MBP: { LipClose: { mode: "absolute", value: 1 } }, O: { JawOpen: 0.7 } };

test("maps an absolute-time vowel viseme to live morph influences", () => {
  const m = mesh(), runtime = createLipSyncRuntime(m, { timeline, mapping, speaker: "BIMO" });
  assert.equal(runtime.applyAt(0.1).symbol, "A");
  assert.equal(m.morphTargetInfluences[0], 0.9);
  assert.ok(Math.abs(m.morphTargetInfluences[1] - 0.72) < 1e-9);
});

test("applies closed-mouth consonant and clears previous targets", () => {
  const m = mesh(), runtime = createLipSyncRuntime(m, { timeline, mapping, speaker: "BIMO" });
  runtime.applyAt(0.1); runtime.applyAt(0.3);
  assert.deepEqual(m.morphTargetInfluences, [0, 0, 1]);
  assert.equal(runtime.applyAt(0.3).symbol, "MBP");
});

test("respects speaker filtering and word gaps", () => {
  const m = mesh(), runtime = createLipSyncRuntime(m, { timeline, mapping, speaker: "BIMO" });
  assert.equal(runtime.applyAt(0.6).symbol, "REST");
  assert.deepEqual(m.morphTargetInfluences, [0, 0, 0]);
});

test("clears controlled targets outside speech", () => {
  const m = mesh(), runtime = createLipSyncRuntime(m, { timeline, mapping });
  runtime.applyAt(0.1);
  assert.equal(runtime.applyAt(1).active, false);
  assert.deepEqual(m.morphTargetInfluences, [0, 0, 0]);
});

test("rejects unknown morph names and malformed time ranges", () => {
  assert.throws(() => createLipSyncRuntime(mesh(), { timeline, mapping: { A: { Missing: 1 } } }), LipSyncRuntimeError);
  assert.throws(() => createLipSyncRuntime(mesh(), { timeline: [{ symbol: "A", start: 1, end: 0, mouth_open: 1 }], mapping }), LipSyncRuntimeError);
});

test("rejects invalid timestamps and use after dispose", () => {
  const runtime = createLipSyncRuntime(mesh(), { timeline, mapping });
  assert.throws(() => runtime.applyAt(NaN), LipSyncRuntimeError);
  runtime.dispose();
  assert.throws(() => runtime.applyAt(0), LipSyncRuntimeError);
});

test("allows independent speaker streams to share absolute timeline", () => {
  const m = mesh(), runtime = createLipSyncRuntime(m, { timeline, mapping, speaker: "JAKA" });
  assert.equal(runtime.applyAt(0.1).active, false);
  assert.equal(runtime.applyAt(0.6).symbol, "O");
  assert.ok(Math.abs(m.morphTargetInfluences[0] - 0.49) < 1e-9);
});
