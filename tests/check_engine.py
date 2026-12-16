"""Run opt-in bridge checks with a clean pinned engine and synthetic inputs only."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

SKILL = Path(__file__).resolve().parents[1] / "skills/openkatana-editing"
SCRIPTS = SKILL / "scripts"


def check_video(path, frames, width, height):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames",
        "-show_streams", "-of", "json", path,
    ])
    video = json.loads(result)["streams"][0]
    if (int(video["nb_read_frames"]), video["width"], video["height"]) != (frames, width, height):
        raise ValueError("Unexpected frame count or dimensions.")
    print(f"Decoded {frames} frames at {width}x{height}", flush=True)


def run(engine, temp):
    bridge = [sys.executable, SCRIPTS / "openkatana_bridge.py",
              "--engine", engine, "--workspace", temp / "projects"]

    def call(tool, **args):
        print(tool, flush=True)
        path = temp / f"{tool}.json"
        path.write_text(json.dumps(args), encoding="utf-8")
        return json.loads(subprocess.check_output([*bridge, "call", tool, "--arguments", path]))

    live = json.loads(subprocess.check_output([*bridge, "catalog"]))
    saved = json.loads((SKILL / "references/catalog.json").read_text(encoding="utf-8"))
    if [op["name"] for op in live] != [op["name"] for op in saved]:
        raise ValueError("Live engine operation names differ from the pinned catalog.")
    print(f"Matched {len(live)} live operation names", flush=True)
    subprocess.run([*bridge, "doctor"], check=True)
    subprocess.run([sys.executable, SCRIPTS / "smoke_ffmpeg.py", "--engine", engine,
                    "--out", temp / "hdr"], check=True)
    check_video(temp / "hdr/bimja-engine-smoke.mp4", 24, 320, 180)

    subprocess.run([sys.executable, SCRIPTS / "probe_runtime.py", "--engine", engine], check=True)
    project = call("create_project", name="Synthetic checks")["project_id"]
    title = call("create_composition", project_id=project, width=640, height=360, frames=6)
    rendered = call("render_composition", project_id=project, path=title["path"])
    check_video(rendered["video"], 6, 640, 360)

    scene = call("create_scene3d", project_id=project, template="product")["scene"]
    call("check_scene3d", project_id=project, scene=scene)
    chunk = call("render_scene3d", project_id=project, scene=scene, start=0, end=5)
    check_video(chunk["video"], 6, 640, 360)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        run(args.engine.resolve(), Path(folder))
