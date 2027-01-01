"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { createMultiCharacterRuntime, MultiCharacterRuntimeError } =
  require("../../nassaurus/renderer/multi_character_runtime.js");

function fakeThree() {
  class Mixer {
    constructor(root) { this.root = root; }
    clipAction() { return { play(){}, stop(){}, setEffectiveWeight(){}, reset(){} }; }
    update() {}
    stopAllAction() {}
    uncacheRoot() {}
  }
  return { AnimationMixer: Mixer };
}
function harness() {
  const scene = { add(){}, remove(){} };
  const loader = { async loadAsync() {
    const root = {
      position: { x:0, y:0, z:0, set(x,y,z){ this.x=x; this.y=y; this.z=z; } },
      rotation: { x:0, y:0, z:0, set(x,y,z){ this.x=x; this.y=y; this.z=z; } },
      lookAt(target) { this.lookedAt = {x:target.x,y:target.y,z:target.z}; }
    };
    return { scene:root, animations:[] };
  }};
  return createMultiCharacterRuntime(fakeThree(), {scene, loader});
}
const character = id => ({character_id:id, asset_status:"ready", asset_uri:id+".glb", animation_clips:[]});

test("applies positions and rotations to independent actors", async () => {
  const runtime = harness();
  await runtime.addActor("hero", character("hero"));
  await runtime.addActor("friend", character("friend"));
  const result = runtime.applyPlacements([
    {actor_id:"hero", position:[1,2,3], rotation:[0,1,0]},
    {actor_id:"friend", position:[4,5,6], look_at_actor_id:"hero"}
  ]);
  assert.equal(result.applied_actor_count, 2);
  assert.deepEqual(runtime.getActorTransform("hero").position, [1,2,3]);
  assert.deepEqual(runtime.getActorTransform("hero").rotation, [0,1,0]);
  assert.deepEqual(runtime.getActorTransform("friend").look_at_actor_id, "hero");
  assert.deepEqual(runtime.getActorTransform("friend").look_at_position, [1,2,3]);
});

test("rejects invalid placement batches before mutating actors", async () => {
  const runtime = harness();
  await runtime.addActor("hero", character("hero"));
  assert.throws(() => runtime.applyPlacements([
    {actor_id:"hero", position:[9,0,0]},
    {actor_id:"ghost", position:[0,0,0]}
  ]), MultiCharacterRuntimeError);
  assert.deepEqual(runtime.getActorTransform("hero").position, [0,0,0]);
});
