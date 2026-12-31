"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { inspectSkinnedRig, SkinnedRigRuntimeError } = require("../../nassaurus/renderer/skinned_rig_runtime.js");

function fixture() {
  const rootBone = { name: "Root" };
  const spineBone = { name: "Spine" };
  const skeleton = { bones: [rootBone, spineBone], boneMatrices: new Float32Array(32) };
  const mesh = { isSkinnedMesh: true, skeleton };
  const root = { traverse(fn) { fn(this); fn(mesh); } };
  return { root, nodeObjects: [rootBone, spineBone], mapping: { root: 0, spine: 1 }, requiredBones: ["root", "spine"] };
}

test("accepts mapped canonical bones present in a live SkinnedMesh skeleton", () => {
  const result = inspectSkinnedRig(fixture());
  assert.equal(result.valid, true);
  assert.equal(result.skinned_mesh_count, 1);
  assert.equal(result.skeleton_count, 1);
  assert.equal(result.total_skeleton_bones, 2);
  assert.deepEqual(result.mapping, { root: 0, spine: 1 });
});

test("rejects scenes without a SkinnedMesh", () => {
  const input = fixture();
  input.root.traverse = fn => fn(input.root);
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("no SkinnedMesh")));
});

test("rejects required node that is not a live skeleton bone", () => {
  const input = fixture();
  input.nodeObjects[1] = { name: "UnskinnedHead" };
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("not a bone")));
  assert.ok(result.errors.some(error => error.includes("required runtime bone")));
});

test("rejects missing or malformed skeleton", () => {
  const input = fixture();
  input.root.traverse = fn => { fn(input.root); fn({ isSkinnedMesh: true, skeleton: null }); };
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("no usable skeleton")));
});

test("rejects invalid bone matrix buffer", () => {
  const input = fixture();
  input.root.traverse = fn => { fn(input.root); fn({ isSkinnedMesh: true, skeleton: { bones: input.nodeObjects, boneMatrices: new Float32Array(8) } }); };
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("invalid boneMatrices")));
});

test("rejects out-of-range and duplicate mapping indices", () => {
  const input = fixture();
  input.mapping = { root: 0, spine: 4, head: 0 };
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("out of range")));
  assert.ok(result.errors.some(error => error.includes("mapped more than once")));
});

test("rejects missing required runtime mapping", () => {
  const input = fixture();
  input.mapping = { root: 0 };
  const result = inspectSkinnedRig(input);
  assert.equal(result.valid, false);
  assert.ok(result.errors.some(error => error.includes("required runtime bone is not bound: spine")));
});

test("requires explicit runtime scene and node inputs", () => {
  assert.throws(() => inspectSkinnedRig({}), SkinnedRigRuntimeError);
  assert.throws(() => inspectSkinnedRig({ root: { traverse() {} } }), SkinnedRigRuntimeError);
});
