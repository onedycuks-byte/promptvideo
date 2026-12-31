#!/usr/bin/env python3
"""Render the uploaded Nassaurus GLB into the approved 30s vertical introduction video."""
from __future__ import annotations

import asyncio
import json
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import pathlib
import shutil
import subprocess
import sys
import time

import edge_tts
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ASSET = ROOT / "characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb"
OUT = ROOT / "artifacts/nassaurus-halo-aku-datang.mp4"
WIDTH, HEIGHT, FPS = 1080, 1920, 30
VOICE = "id-ID-ArdiNeural"
SCENES = [
    {"start": 0, "end": 6, "clip": "Idle", "text": "Halo, teman-teman! Kenalkan, aku Nassaurus!", "camera": "medium"},
    {"start": 6, "end": 13, "clip": "Walk", "text": "Aku datang untuk menemani kalian dengan cerita-cerita seru dan petualangan menarik!", "camera": "full"},
    {"start": 13, "end": 21, "clip": "Jump", "text": "Siap-siap ya! Karena setiap hari selalu ada hal baru yang bisa kita pelajari!", "camera": "low"},
    {"start": 21, "end": 30, "clip": "Victory", "text": "Yuk, ikuti petualanganku! Jangan lupa, kita bertemu lagi di video berikutnya!", "camera": "close"},
]
EXPECTED_SHA256 = "5a6d7c5b84e8432b3e99c0944b95fb9153383f5fc77349a5ea7ee983ad637e03"


def run(args: list[str]) -> str:
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


async def make_voice(path: pathlib.Path, text: str) -> None:
    await edge_tts.Communicate(text, VOICE, rate="+0%").save(str(path))


def main() -> None:
    if not ASSET.is_file():
        raise SystemExit(f"Missing uploaded character GLB: {ASSET}")
    import hashlib
    digest = hashlib.sha256(ASSET.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"GLB checksum mismatch: {digest}")
    if not (HERE / "node_modules/three/build/three.module.js").is_file():
        raise SystemExit("Three.js missing; install nassaurus/renderer dependencies")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    work = OUT.parent / "nassaurus-halo-aku-datang-work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    audio_files = []
    for index, scene in enumerate(SCENES):
        audio = work / f"voice-{index + 1}.mp3"
        asyncio.run(make_voice(audio, scene["text"]))
        audio_files.append(audio)

    html = r"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#101b2b}
#stage{width:1080px;height:1920px;position:relative}
canvas{display:block}
#subtitle{position:absolute;left:7%;right:7%;bottom:9%;min-height:110px;
 color:#fff;text-align:center;font:700 47px/1.28 system-ui,sans-serif;
 text-shadow:0 3px 5px #07111c,0 0 14px #07111c;
 background:rgba(8,20,32,.42);border-radius:26px;padding:25px 24px;
 box-sizing:border-box}
</style>
<div id="stage"><div id="subtitle"></div></div>
<script type="importmap">{"imports":{"three":"./node_modules/three/build/three.module.js"}}</script>
<script type="module">
import * as THREE from "./node_modules/three/build/three.module.js";
import {GLTFLoader} from "./node_modules/three/examples/jsm/loaders/GLTFLoader.js";
const status={ready:false,error:null};
try{
 const renderer=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
 renderer.setPixelRatio(1);renderer.setSize(1080,1920,false);
 renderer.outputColorSpace=THREE.SRGBColorSpace;
 renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.15;
 document.querySelector("#stage").prepend(renderer.domElement);
 const scene=new THREE.Scene();scene.background=new THREE.Color("#9ac7df");
 scene.fog=new THREE.Fog("#9ac7df",18,42);
 const camera=new THREE.PerspectiveCamera(34,1080/1920,.1,100);
 scene.add(new THREE.HemisphereLight(0xffffff,0x64758b,2.1));
 const key=new THREE.DirectionalLight(0xfff0d4,3.2);key.position.set(-5,9,8);scene.add(key);
 const fill=new THREE.DirectionalLight(0xc8e8ff,1.4);fill.position.set(5,4,-5);scene.add(fill);
 const floor=new THREE.Mesh(new THREE.CircleGeometry(8,64),new THREE.MeshStandardMaterial({color:"#78a66c",roughness:1}));
 floor.rotation.x=-Math.PI/2;floor.position.y=-.04;scene.add(floor);
 const platform=new THREE.Mesh(new THREE.CylinderGeometry(2.5,2.7,.22,64),new THREE.MeshStandardMaterial({color:"#e7c66f",roughness:.72}));
 platform.position.y=.08;scene.add(platform);
 const decorMat=new THREE.MeshStandardMaterial({color:"#f7e4a8",roughness:.8});
 for(let i=0;i<9;i++){
   const a=i*Math.PI*2/9, r=4.5+(i%3)*.45;
   const orb=new THREE.Mesh(new THREE.SphereGeometry(.22+(i%2)*.12,18,12),decorMat);
   orb.position.set(Math.cos(a)*r,1.5+(i%4)*.65,Math.sin(a)*r-1);scene.add(orb);
 }
 const gltf=await new GLTFLoader().loadAsync("../../characters/nassaurus_rigged_v1/e5476e70-073a-4933-95a0-65af4d50fdf3-rigged.glb");
 const root=gltf.scene;scene.add(root);
 const bounds=new THREE.Box3().setFromObject(root), size=bounds.getSize(new THREE.Vector3());
 const scale=3.55/Math.max(size.y,.001);root.scale.setScalar(scale);
 root.position.y=-bounds.min.y*scale;
 const centerX=(bounds.min.x+bounds.max.x)*.5*scale;
 root.position.x=-centerX;
 const mixer=new THREE.AnimationMixer(root);
 const clips=gltf.animations;
 const indices={Idle:0,Walk:1,Jump:3,Victory:9};
 for(const [name,index] of Object.entries(indices)){
   if(!clips[index]||clips[index].name!==name)throw new Error("Animation mapping mismatch: "+name);
 }
 const actions=clips.map(c=>mixer.clipAction(c));
 for(const action of actions){action.enabled=false;action.stop();}
 const shots=[
  {start:0,end:2,clip:"Idle",camera:"medium",subtitle:"Halo, teman-teman!"},
  {start:2,end:6,clip:"Wave",camera:"medium",subtitle:"Kenalkan, aku Nassaurus!"},
  {start:6,end:13,clip:"Walk",camera:"full",subtitle:"Aku datang untuk menemani kalian dengan cerita-cerita seru dan petualangan menarik!"},
  {start:13,end:21,clip:"Jump",camera:"low",subtitle:"Siap-siap ya! Karena setiap hari selalu ada hal baru yang bisa kita pelajari!"},
  {start:21,end:26,clip:"Victory",camera:"close",subtitle:"Yuk, ikuti petualanganku!"},
  {start:26,end:30,clip:"Idle",camera:"close",subtitle:"Jangan lupa, kita bertemu lagi di video berikutnya!"}
 ];
 function cameraFor(kind){
  if(kind==="full"){camera.position.set(0,2.05,8.9);camera.fov=34;}
  else if(kind==="low"){camera.position.set(0,.95,7.8);camera.fov=32;}
  else if(kind==="close"){camera.position.set(0,2.55,6.4);camera.fov=39;}
  else{camera.position.set(0,2.15,7.2);camera.fov=35;}
  camera.updateProjectionMatrix();camera.lookAt(0,1.65,0);
 }
 window.draw=(seconds)=>{
   const shot=shots.find(s=>seconds>=s.start&&seconds<s.end)||shots[shots.length-1];
   const index=clips.findIndex(c=>c.name===shot.clip);
   for(let i=0;i<actions.length;i++){
     const a=actions[i];
     if(i===index){
       if(!a.isRunning()){a.reset();a.enabled=true;a.setEffectiveWeight(1);a.play();}
       a.paused=true;a.time=(seconds-shot.start)%Math.max(clips[i].duration,.01);
     }else if(a.isRunning()){a.stop();a.enabled=false;}
   }
   mixer.update(0);
   root.position.z=Math.sin(seconds*.8)*.06;
   root.rotation.y=0;
   cameraFor(shot.camera);
   document.querySelector("#subtitle").textContent=shot.subtitle;
   renderer.render(scene,camera);
 };
 window.__NASSAURUS_RENDER__={status:"PASS",animation_count:clips.length,character:"nassaurus_rigged_v1"};
 status.ready=true;status.status="PASS";window.NASSAURUS_READY=status;
}catch(error){status.error=String(error&&error.stack||error);window.NASSAURUS_READY=status;}
</script>"""
    pagefile = work / "render.html"
    # Resolve local imports from repository root using a temporary root-level page.
    pagefile = HERE / "nassaurus-render-temp.html"
    pagefile.write_text(html, encoding="utf-8")
    frames = work / "frames"
    frames.mkdir()
    errors: list[str] = []
    started = time.monotonic()
    handler = lambda *args, **kwargs: SimpleHTTPRequestHandler(*args, directory=str(ROOT), **kwargs)
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader",
                                               "--enable-unsafe-swiftshader", "--allow-file-access-from-files"])
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/nassaurus/renderer/nassaurus-render-temp.html", wait_until="load")
            page.wait_for_function("window.NASSAURUS_READY !== undefined", timeout=90000)
            ready = page.evaluate("window.NASSAURUS_READY")
            if ready.get("status") != "PASS":
                raise RuntimeError(ready.get("error", "GLB renderer failed to initialize"))
            count = 30 * FPS
            for frame in range(count):
                if time.monotonic() - started > 1500:
                    raise TimeoutError(f"Render timeout at frame {frame}/{count}")
                page.evaluate("t => window.draw(t)", frame / FPS)
                page.screenshot(path=str(frames / f"{frame:05d}.jpg"), type="jpeg", quality=91)
            browser.close()
        if errors:
            raise RuntimeError("Browser errors: " + "; ".join(errors))
        video_only = work / "video-only.mp4"
        run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i",
             str(frames / "%05d.jpg"), "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
             "-crf", "19", "-movflags", "+faststart", str(video_only)])
        args = ["ffmpeg", "-v", "error", "-y", "-i", str(video_only)]
        for audio in audio_files:
            args += ["-i", str(audio)]
        filters = []
        labels = []
        for i, scene in enumerate(SCENES):
            delay = int((scene["start"] + .35) * 1000)
            filters.append(f"[{i+1}:a]adelay={delay}|{delay},atrim=duration={scene['end']-scene['start']-.1}[a{i}]")
            labels.append(f"[a{i}]")
        filters.append("".join(labels) + f"amix=inputs={len(labels)}:duration=longest:dropout_transition=0,apad,atrim=duration=30[aout]")
        args += ["-filter_complex", ";".join(filters), "-map", "0:v:0", "-map", "[aout]",
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", "30",
                 "-movflags", "+faststart", str(OUT)]
        run(args)
        probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(OUT)]))
        video = next((s for s in probe["streams"] if s["codec_type"] == "video"), None)
        audio = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
        duration = float(probe["format"]["duration"])
        if not video or video.get("codec_name") != "h264" or (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
            raise RuntimeError("MP4 video stream validation failed")
        if not audio or audio.get("codec_name") != "aac" or not 29.8 <= duration <= 30.2:
            raise RuntimeError(f"MP4 audio/duration validation failed: audio={bool(audio)}, duration={duration}")
        print(json.dumps({"status": "PASS", "file": str(OUT.relative_to(ROOT)),
                          "duration_seconds": duration, "resolution": f"{WIDTH}x{HEIGHT}",
                          "fps": FPS, "video_codec": "h264", "audio_codec": "aac",
                          "voice": VOICE, "background_music": "none", "character": "nassaurus_rigged_v1",
                          "animations": [s["clip"] for s in SCENES]}, indent=2))
    finally:
        server.shutdown()
        server_thread.join(timeout=2)
        pagefile.unlink(missing_ok=True)
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    main()
