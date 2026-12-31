#!/usr/bin/env python3
"""Render an isolated silent Three.js preview; never called by production."""
import json,pathlib,shutil,subprocess,sys,time
from playwright.sync_api import sync_playwright
HERE=pathlib.Path(__file__).resolve().parent;W,H,FPS=1080,1920,30
def run(cmd):return subprocess.run(cmd,check=True,capture_output=True,text=True)
def main():
 if len(sys.argv)!=4 or sys.argv[3]!="--silent-preview":raise SystemExit("Usage: render_preview.py input.json output.mp4 --silent-preview")
 src=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve();three=HERE/'node_modules/three/build/three.min.js'
 if not src.is_file():raise SystemExit(f"Storyboard not found: {src}")
 if not three.is_file():raise SystemExit("Three.js missing; run npm install in nassaurus/renderer")
 data=json.loads(src.read_text(encoding='utf-8'));scenes=data.get('adegan')
 if not isinstance(scenes,list) or not scenes:raise SystemExit("adegan must be a non-empty list")
 out.parent.mkdir(parents=True,exist_ok=True);frames=out.parent/(out.stem+'_frames');frames.mkdir(parents=True,exist_ok=True);payload=json.dumps(data,ensure_ascii=False).replace('</','<\\/')
 html=f'''<!doctype html><meta charset="utf-8"><style>body{{margin:0;background:#111}}#sub{{position:absolute;top:76%;width:100%;text-align:center;color:white;font:bold 48px sans-serif;text-shadow:0 3px 8px #000;padding:0 5%;box-sizing:border-box}}</style><div id="sub"></div><script>window.NASKAH={payload}</script><script src="{three.as_uri()}"></script><script src="{(HERE/'model_loader_bridge.js').as_uri()}"></script><script src="{(HERE/'smoke_engine.js').as_uri()}"></script>'''
 pagefile=frames/'render.html';pagefile.write_text(html,encoding='utf-8');errors=[];start=time.monotonic()
 with sync_playwright() as p:
  browser=p.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files']);page=browser.new_page(viewport={'width':W,'height':H});page.on('pageerror',lambda e:errors.append(str(e)));page.goto(pagefile.as_uri(),wait_until='load');page.wait_for_function('window.NASSAURUS_READY !== undefined',timeout=60000);page.evaluate('window.NASSAURUS_READY');count=int(page.evaluate('window.TOTAL'))
  for i in range(count):
   if time.monotonic()-start>480:browser.close();raise SystemExit(f"Render timeout at frame {i}/{count}")
   page.evaluate('i=>window.draw(i)',i);page.screenshot(path=str(frames/f'{i:05d}.jpg'),type='jpeg',quality=90)
  browser.close()
 if errors:raise SystemExit('Browser errors: '+'; '.join(errors))
 run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-i',str(frames/'%05d.jpg'),'-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',str(out)])
 probe=json.loads(run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)]).stdout);v=next((x for x in probe['streams'] if x['codec_type']=='video'),None);dur=float(probe['format']['duration']);expected=sum(float(x['durasi']) for x in scenes)
 if not v or v.get('codec_name')!='h264' or(v.get('width'),v.get('height'))!=(W,H) or dur<expected-.15 or any(x['codec_type']=='audio' for x in probe['streams']):raise SystemExit('MP4 validation failed: require silent H.264 1080x1920 with expected duration')
 print(json.dumps({'status':'PASS','duration_seconds':dur,'frames':count,'resolution':f'{W}x{H}','fps':FPS,'codec':'h264','audio':'none','renderer':'Three.js + Chromium SwiftShader smoke harness'},indent=2));shutil.rmtree(frames)
if __name__=='__main__':main()
