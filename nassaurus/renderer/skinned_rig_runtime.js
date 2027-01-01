"use strict";

/**
 * Stage 6O: inspect the live Three.js scene for usable skinned meshes and
 * verify canonical rig mappings against the actual Skeleton.bones objects.
 * This is a runtime structural gate; it does not prove visual deformation.
 */
class SkinnedRigRuntimeError extends Error {
  constructor(message) { super(message); this.name = "SkinnedRigRuntimeError"; }
}

function inspectSkinnedRig(options = {}) {
  const root = options.root;
  const nodeObjects = options.nodeObjects;
  const mapping = options.mapping;
  const requiredBones = options.requiredBones || [];

  if (!root || typeof root.traverse !== "function") {
    throw new SkinnedRigRuntimeError("a traversable Three.js root is required");
  }
  if (!Array.isArray(nodeObjects)) {
    throw new SkinnedRigRuntimeError("nodeObjects must be the loaded glTF node array");
  }
  if (!mapping || typeof mapping !== "object" || Array.isArray(mapping)) {
    throw new SkinnedRigRuntimeError("canonical bone mapping must be an object");
  }
  if (!Array.isArray(requiredBones) || requiredBones.some(id => typeof id !== "string" || !id)) {
    throw new SkinnedRigRuntimeError("requiredBones must be an array of non-empty IDs");
  }

  const meshes = [];
  root.traverse(object => {
    if (object && object.isSkinnedMesh === true) meshes.push(object);
  });

  const errors = [];
  if (!meshes.length) errors.push("scene contains no SkinnedMesh");
  const skeletons = new Set();
  for (let i = 0; i < meshes.length; i += 1) {
    const mesh = meshes[i];
    const skeleton = mesh.skeleton;
    if (!skeleton || !Array.isArray(skeleton.bones) || !skeleton.bones.length) {
      errors.push(`skinned mesh ${i} has no usable skeleton bones`);
      continue;
    }
    skeletons.add(skeleton);
    if (skeleton.boneMatrices != null &&
        (!ArrayBuffer.isView(skeleton.boneMatrices) ||
         skeleton.boneMatrices.length < skeleton.bones.length * 16)) {
      errors.push(`skinned mesh ${i} has an invalid boneMatrices buffer`);
    }
  }

  const resolved = {};
  const usedNodes = new Set();
  for (const [boneId, nodeIndex] of Object.entries(mapping)) {
    if (!Number.isInteger(nodeIndex) || nodeIndex < 0 || nodeIndex >= nodeObjects.length) {
      errors.push(`${boneId}: mapped glTF node index is out of range`);
      continue;
    }
    if (usedNodes.has(nodeIndex)) {
      errors.push(`glTF node ${nodeIndex} is mapped more than once`);
      continue;
    }
    usedNodes.add(nodeIndex);
    const object = nodeObjects[nodeIndex];
    if (!object) {
      errors.push(`${boneId}: mapped glTF node object is unavailable`);
      continue;
    }
    const found = meshes.some(mesh => mesh.skeleton &&
      Array.isArray(mesh.skeleton.bones) && mesh.skeleton.bones.includes(object));
    if (!found) {
      errors.push(`${boneId}: mapped node is not a bone in any loaded SkinnedMesh skeleton`);
      continue;
    }
    resolved[boneId] = nodeIndex;
  }

  for (const boneId of requiredBones) {
    if (!Object.prototype.hasOwnProperty.call(resolved, boneId)) {
      errors.push(`required runtime bone is not bound: ${boneId}`);
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    skinned_mesh_count: meshes.length,
    skeleton_count: skeletons.size,
    total_skeleton_bones: meshes.reduce((sum, mesh) =>
      sum + (mesh.skeleton && Array.isArray(mesh.skeleton.bones) ? mesh.skeleton.bones.length : 0), 0),
    mapping: Object.fromEntries(Object.keys(resolved).sort().map(key => [key, resolved[key]]))
  };
}

const NassaurusSkinnedRigRuntime = { SkinnedRigRuntimeError, inspectSkinnedRig };
if (typeof module !== "undefined" && module.exports) module.exports = NassaurusSkinnedRigRuntime;
if (typeof globalThis !== "undefined") globalThis.NassaurusSkinnedRigRuntime = NassaurusSkinnedRigRuntime;
