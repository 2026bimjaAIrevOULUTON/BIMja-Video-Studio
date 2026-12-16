"""Exercise real upstream trimming, frame preparation and HDR finishing without Chromium.

Run with the engine environment's Python:
python smoke_ffmpeg.py --engine /path/OpenKatana --out /new/output/folder
Output is a synthetic test card, not a BIMja production reel.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    args = p.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    engine = args.engine.resolve()
    bridge = Path(__file__).with_name('openkatana_bridge.py')
    def call(tool, payload):
        f = out/(tool+'-arguments.json')
        f.write_text(json.dumps(payload, indent=2))
        raw = subprocess.check_output([sys.executable,str(bridge),'--engine',str(engine),'--workspace',str(out/'projects'),'call',tool,'--arguments',str(f)],text=True)
        (out/(tool+'-receipt.json')).write_text(raw)
        return json.loads(raw)
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=24','-t','2','-c:v','libx264','-pix_fmt','yuv420p',str(out/'fixture.mp4')],check=True)
    project = call('create_project',{'name':'BIMja FFmpeg verification','project_id':'smoke'})
    imported = call('import_media',{'project_id':'smoke','source':str(out/'fixture.mp4'),'rights':'original synthetic fixture','start':0.5,'duration':1,'max_width':320})
    from PIL import Image, ImageDraw
    im=Image.new('RGBA',(320,180),(0,0,0,0))
    d=ImageDraw.Draw(im)
    d.rectangle((0,140,320,180),fill=(15,15,15,220))
    d.text((12,152),'BIMja | Engine smoke test',fill=(255,255,255,255))
    im.save(Path(project['directory'])/'label.png')
    document={'schema':'openkatana.hdr/1','canvas':{'width':320,'height':180,'fps':24,'frames':24},'output':{'transfer':'pq','peak_nits':1000},'clips':[{'source':imported['path'],'start':0,'frames':24,'source_color':'bt709','fade_in':4,'fade_out':4}],'overlays':[{'source':'label.png','start':0,'frames':24,'white_nits':203}]}
    rendered = call('render_hdr',{'project_id':'smoke','document':document})
    shutil.copy2(rendered['preview'],out/'bimja-engine-smoke.mp4')
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(out/'bimja-engine-smoke.mp4')],text=True))
    v=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert (v['width'],v['height'],int(v['nb_read_frames']))==(320,180,24)
    assert abs(float(v['duration'])-1)<0.05
    (out/'verification.json').write_text(json.dumps({'passed':True,'width':320,'height':180,'frames':24,'duration':1,'scope':'synthetic trim + PNG overlay + fade + HDR/SDR export; no Canvas/3D/Comfy verification'},indent=2))
    print(out/'bimja-engine-smoke.mp4')

if __name__=='__main__':
    main()
