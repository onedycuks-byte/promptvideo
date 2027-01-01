"""Browser acceptance for the uploaded Nassaurus GLB (no MP4 rendering)."""
from __future__ import annotations

import hashlib
import json
import re
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
ASSET = ROOT / "characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb"
EXPECTED_SIZE = 23_366_180
EXPECTED_SHA256 = "5a6d7c5b84e8432b3e99c0944b95fb9153383f5fc77349a5ea7ee983ad637e03"
EXPECTED_CLIPS = [
    "Idle", "Walk", "Run", "Jump", "Wave", "Dance",
    "Punch", "Kick", "Crouch idle", "Victory", "Zombie walk", "Fall down",
]
VISUAL_OUTPUT = ROOT / "artifacts/nassaurus-character-review"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main() -> None:
    if not ASSET.is_file():
        raise SystemExit(f"FAIL: missing GLB: {ASSET}")
    actual_size = ASSET.stat().st_size
    actual_hash = hashlib.sha256(ASSET.read_bytes()).hexdigest()
    if actual_size != EXPECTED_SIZE:
        raise SystemExit(f"FAIL: size mismatch: {actual_size} != {EXPECTED_SIZE}")
    if actual_hash != EXPECTED_SHA256:
        raise SystemExit(f"FAIL: SHA-256 mismatch: {actual_hash}")

    handler = lambda *args, **kwargs: QuietHandler(*args, directory=str(ROOT), **kwargs)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto(base + "/", wait_until="domcontentloaded")
            page.add_script_tag(
                type="importmap",
                content=json.dumps({
                    "imports": {
                        "three": base + "/nassaurus/renderer/node_modules/three/build/three.module.js"
                    }
                }),
            )
            result = page.evaluate(
                """async ({base, expectedClips}) => {
                  const THREE = await import(base + '/nassaurus/renderer/node_modules/three/build/three.module.js');
                  const { GLTFLoader } = await import(base + '/nassaurus/renderer/node_modules/three/examples/jsm/loaders/GLTFLoader.js');
                  const url = base + '/characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb';
                  const gltf = await new GLTFLoader().loadAsync(url);
                  const meshes = [];
                  gltf.scene.traverse(o => { if (o.isSkinnedMesh) meshes.push(o); });
                  const joints = new Set(meshes.flatMap(m => m.skeleton.bones));
                  const clips = gltf.animations.map(a => a.name);
                  if (!meshes.length) throw new Error('No SkinnedMesh loaded');
                  if (joints.size !== 24) throw new Error('Expected 24 joints; got ' + joints.size);
                  if (clips.length !== expectedClips.length) throw new Error('Expected 12 clips; got ' + clips.length);
                  for (const name of expectedClips) if (!clips.includes(name)) throw new Error('Missing animation: ' + name);
                  const mixer = new THREE.AnimationMixer(gltf.scene);
                  for (const clip of gltf.animations) {
                    const action = mixer.clipAction(clip);
                    action.reset().play();
                    mixer.update(Math.min(0.15, clip.duration / 3));
                    action.stop();
                  }
                  gltf.scene.updateMatrixWorld(true);
                  for (const bone of joints) {
                    if (![...bone.matrixWorld.elements].every(Number.isFinite)) {
                      throw new Error('Non-finite bone matrix: ' + bone.name);
                    }
                  }
                  return {skinned_meshes: meshes.length, joints: joints.size, clips, mixer: 'PASS'};
                }""",
                {"base": base, "expectedClips": EXPECTED_CLIPS},
            )
            # Capture the actual character-import harness once per animation.
            # These are QA review images, not production renders.
            review_page = browser.new_page(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
            review_page.goto(base + "/nassaurus/renderer/character_import_integration.html", wait_until="networkidle")
            review_page.wait_for_function(
                "() => document.querySelector('#clip') && !document.querySelector('#clip').disabled && window.__NASSAURUS_CHARACTER_IMPORT__?.status === 'PASS'",
                timeout=60000,
            )
            VISUAL_OUTPUT.mkdir(parents=True, exist_ok=True)
            review_page.screenshot(path=str(VISUAL_OUTPUT / "00-character-overview.png"), full_page=True)
            for clip_name in EXPECTED_CLIPS:
                review_page.locator("#clip").select_option(label=clip_name)
                review_page.wait_for_timeout(650)
                safe_name = re.sub(r"[^a-z0-9]+", "-", clip_name.lower()).strip("-")
                review_page.screenshot(path=str(VISUAL_OUTPUT / f"{safe_name}.png"), full_page=True)
            print("VISUAL REVIEW ARTIFACTS:", len(EXPECTED_CLIPS) + 1, "PNG files at", VISUAL_OUTPUT)
            browser.close()
    finally:
        server.shutdown()
        thread.join(timeout=2)

    print("SHA256 PASS:", actual_hash)
    print("SIZE PASS:", actual_size)
    print("BROWSER GLTFLOADER PASS:", result["skinned_meshes"], "skinned mesh(es)")
    print("JOINTS PASS:", result["joints"])
    print("ANIMATION MIXER PASS:", len(result["clips"]), "clips")
    print("RESULT: PASS_UPLOADED_CHARACTER_ASSET")


if __name__ == "__main__":
    main()
