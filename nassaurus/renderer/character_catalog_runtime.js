"use strict";

/** Additive scene-level character selection; never changes the project default. */
class CharacterCatalogRuntimeError extends Error {
  constructor(message) { super(message); this.name = "CharacterCatalogRuntimeError"; }
}

function mergeAdditiveCharacterCatalog(existingCatalog, additionsDocument) {
  if (!existingCatalog || !Array.isArray(existingCatalog.characters) ||
      typeof existingCatalog.default_character_id !== "string") {
    throw new CharacterCatalogRuntimeError("existing catalog and its default character are required");
  }
  if (!additionsDocument || !Array.isArray(additionsDocument.characters) ||
      additionsDocument.mode !== "additive" ||
      additionsDocument.preserve_existing_default !== true) {
    throw new CharacterCatalogRuntimeError("additions document must declare additive mode and preserve the existing default");
  }
  const characters = existingCatalog.characters.map(item => ({ ...item }));
  const ids = new Set(characters.map(item => item.character_id));
  for (const item of additionsDocument.characters) {
    if (!item || typeof item.character_id !== "string" || !item.character_id.trim()) {
      throw new CharacterCatalogRuntimeError("every added character needs a stable character_id");
    }
    if (ids.has(item.character_id)) {
      throw new CharacterCatalogRuntimeError("duplicate character_id: " + item.character_id);
    }
    if (typeof item.asset_uri !== "string" || !item.asset_uri.trim() ||
        item.asset_uri.startsWith("/") || item.asset_uri.includes("\\") ||
        item.asset_uri.includes(String.fromCharCode(0)) || item.asset_uri.split("/").includes("..")) {
      throw new CharacterCatalogRuntimeError("character asset_uri must be a safe relative path");
    }
    if (!Array.isArray(item.animation_clips) || !item.animation_clips.length) {
      throw new CharacterCatalogRuntimeError("character must declare animation clips");
    }
    ids.add(item.character_id);
    characters.push({ ...item });
  }
  if (!ids.has(existingCatalog.default_character_id)) {
    throw new CharacterCatalogRuntimeError("existing default character is missing after merge");
  }
  return {
    characters,
    default_character_id: existingCatalog.default_character_id,
    additions_mode: "additive"
  };
}

function resolveSceneCharacter(scene, catalog) {
  if (!scene || typeof scene !== "object") {
    throw new CharacterCatalogRuntimeError("scene metadata is required");
  }
  const selectedId = scene.character_id || catalog.default_character_id;
  const selected = catalog.characters.find(item => item.character_id === selectedId);
  if (!selected) throw new CharacterCatalogRuntimeError("unknown scene character: " + selectedId);
  if (selected.asset_status !== "ready") {
    throw new CharacterCatalogRuntimeError("character asset is not ready: " + selectedId);
  }
  return { ...selected };
}

const NassaurusCharacterCatalog = {
  CharacterCatalogRuntimeError,
  mergeAdditiveCharacterCatalog,
  resolveSceneCharacter
};
if (typeof module !== "undefined" && module.exports) module.exports = NassaurusCharacterCatalog;
if (typeof globalThis !== "undefined") globalThis.NassaurusCharacterCatalog = NassaurusCharacterCatalog;
