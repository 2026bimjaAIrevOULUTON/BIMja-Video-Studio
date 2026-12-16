"""Verify executables, not merely PATH entries. Run in the engine Python environment."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine',type=Path,required=True)
    args=p.parse_args()
    engine=args.engine.resolve()
    result={'ffmpeg_executable':False,'browser_launch':False,'full_capability_parity':False}
    try:
        subprocess.run(['ffmpeg','-version'],check=True,capture_output=True,timeout=15)
        result['ffmpeg_executable']=True
    except (OSError,subprocess.SubprocessError) as exc:
        result['ffmpeg_error']=str(exc)
    code='from openkatana.render import chrome_path; from playwright.sync_api import sync_playwright\nwith sync_playwright() as p:\n b=p.chromium.launch(executable_path=chrome_path(),headless=True); b.close()'
    try:
        subprocess.run([sys.executable,'-c',code],cwd=engine,check=True,capture_output=True,text=True,timeout=30)
        result['browser_launch']=True
    except (OSError,subprocess.SubprocessError) as exc:
        result['browser_error']=str(exc)
        if isinstance(exc,subprocess.CalledProcessError):
            result['browser_detail']=exc.stderr[-3500:]
    result['canvas_runtime_launch_ready']=result['ffmpeg_executable'] and result['browser_launch']
    result['note']='A launch pass is not a render, 3D, Comfy, model, MCP or visual-quality verification.'
    print(json.dumps(result,indent=2))
    return 0 if result['canvas_runtime_launch_ready'] else 1

if __name__=='__main__':
    raise SystemExit(main())
