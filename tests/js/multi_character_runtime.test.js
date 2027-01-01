"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { createMultiCharacterRuntime, MultiCharacterRuntimeError } =
  require("../../nassaurus/renderer/multi_character_runtime.js");

function fakeThree() {
  const mixers = [];
  class Mixer {
    constructor(root) { this.root = root; this.updated = []; this.actions = []; mixers.push(this); }
    clipAction(clip) {
      const action = {
        clip, played: false, stopped: false, weight: 1,
        play() { this.played = true; return this; },
        stop() { this.stopped = true; return this; },
        reset() { this.resetCalled = true; return this; },
        setEffectiveWeight(value) { this.weight = value; return this; },
        fadeIn(value) { this.fadeInSeconds = value; return this; },
        fadeOut(value) { this.fadeOutSeconds = value; return this; }
      };
      this.actions.push(action);
      return action;
    }
    update(delta) { this.updated.push(delta); }
    stopAllAction() { this.stoppedAll = true; }
    uncacheRoot(root) { this.uncached = root; }
  }
  return { AnimationMixer: Mixer, mixers };
}
function character(id, uri, clips) {
  return { character_id:id, asset_uri:uri, asset_status:"ready", animation_clips:clips };
}
const clipsA = [
  {id:"idle",name:"Idle",duration_seconds:2},
  {id:"walk",name:"Walk",duration_seconds:1}
];
const clipsB = [
  {id:"rb_idle",name:"Idle",duration_seconds:3},
  {id:"wave",name:"Wave",duration_seconds:1.5}
];
function harness() {
  const THREE = fakeThree(), added = [], removed = [], urls = [];
  const scene = { add(root) { added.push(root); }, remove(root) { removed.push(root); } };
  const loader = { async loadAsync(url) {
    urls.push(url);
    const name = url.includes("rocket") ? "Wave" : "Idle";
    return { scene:{ url }, animations:[{name,duration:2}] };
  }};
  return { THREE, added, removed, urls,
    runtime:createMultiCharacterRuntime(THREE,{scene,loader}) };
}

test("loads two actors independently without replacing either root", async () => {
  const h = harness();
  await h.runtime.addActor("hero", character("legacy","legacy.glb",[clipsA[0]]));
  await h.runtime.addActor("friend", character("rocketbox","rocket.glb",[clipsB[1]]));
  assert.equal(h.added.length,2);
  assert.notEqual(h.added[0],h.added[1]);
  assert.equal(h.runtime.getActor("hero").character_id,"legacy");
  assert.equal(h.runtime.getActor("friend").character_id,"rocketbox");
  assert.equal(h.THREE.mixers.length,2);
  assert.deepEqual(h.urls,["legacy.glb","rocket.glb"]);
});

test("plays actor-specific clips and updates each mixer", async () => {
  const h = harness();
  await h.runtime.addActor("hero", character("legacy","legacy.glb",[clipsA[0]]));
  await h.runtime.addActor("friend", character("rocketbox","rocket.glb",[clipsB[1]]));
  assert.equal(h.runtime.play("hero","idle").clip_name,"Idle");
  assert.equal(h.runtime.play("friend","Wave",{fade_seconds:0.2}).clip_id,"wave");
  assert.equal(h.THREE.mixers[1].actions[0].fadeInSeconds,0.2);
  assert.deepEqual(h.runtime.update(0.016),{updated_actor_count:2,delta_seconds:0.016});
  assert.deepEqual(h.THREE.mixers.map(m=>m.updated),[[0.016],[0.016]]);
});

test("rejects unavailable character, missing clip, duplicate actor and invalid time", async () => {
  const h = harness();
  await assert.rejects(() => h.runtime.addActor("pending",
    {...character("x","x.glb",clipsA),asset_status:"pending_visual_review"}),
    MultiCharacterRuntimeError);
  await h.runtime.addActor("hero",character("legacy","legacy.glb",[clipsA[0]]));
  await assert.rejects(() => h.runtime.addActor("hero",
    character("legacy","legacy.glb",[clipsA[0]])),MultiCharacterRuntimeError);
  assert.throws(() => h.runtime.play("hero","Walk"),MultiCharacterRuntimeError);
  assert.throws(() => h.runtime.update(-1),MultiCharacterRuntimeError);
});

test("removes one actor without affecting the other and disposes cleanly", async () => {
  const h = harness();
  await h.runtime.addActor("hero",character("legacy","legacy.glb",[clipsA[0]]));
  await h.runtime.addActor("friend",character("rocketbox","rocket.glb",[clipsB[1]]));
  assert.equal(h.runtime.removeActor("hero"),true);
  assert.equal(h.runtime.getActor("hero"),null);
  assert.equal(h.runtime.getActor("friend").character_id,"rocketbox");
  assert.equal(h.removed.length,1);
  h.runtime.dispose();
  assert.equal(h.removed.length,2);
  assert.throws(() => h.runtime.update(0),MultiCharacterRuntimeError);
});

test("rejects a declared clip absent from loaded GLB", async () => {
  const h = harness();
  await assert.rejects(() => h.runtime.addActor("friend",
    character("rocketbox","rocket.glb",[clipsB[0]])),MultiCharacterRuntimeError);
  assert.equal(h.added.length,0);
});
