"""Frame-rate conversion for low-frame-rate renders (for example 6 fps Navisworks output).

Modes:
- interpolate (default): FFmpeg minterpolate motion-compensated interpolation, or the
  RIFE interpolator when `engine="rife"` and a rife-ncnn-vulkan binary is installed.
- blend: cross-dissolve neighbouring frames. Soft, never warps.
- repeat: hold each frame. Exact, steppy motion.

Interpolation guesses the in-between frames from motion. Thin parts (railings, mullions,
cables, grid lines) and fast camera turns can warp or smear. When they do, use blend or
repeat for that shot.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from . import ffmpeg, sequence as seqmod

MODES = ("interpolate", "blend", "repeat")
ENGINES = ("ffmpeg", "rife")
WARNING = ("Motion interpolation can warp thin parts (railings, mullions, cables, grid lines) and fast camera "
           "turns. Check the result frame by frame; if a shot warps, re-run it with mode 'blend' or 'repeat'.")


def rife_binary() -> str | None:
    """Path to rife-ncnn-vulkan (MIT licence) if the user installed it; never bundled."""
    explicit = os.environ.get("BVS_RIFE")
    if explicit and Path(explicit).exists():
        return explicit
    return shutil.which("rife-ncnn-vulkan")


def filter_for(mode: str, target_fps: float, quality: str = "high") -> str:
    """FFmpeg filter that retimes a stream to `target_fps`."""
    if mode not in MODES:
        raise ValueError(f"Unknown retime mode {mode!r}; choose from {', '.join(MODES)}")
    if mode == "repeat":
        return f"fps={target_fps}"
    if mode == "blend":
        return f"framerate=fps={target_fps}:interp_start=0:interp_end=255:scene=100"
    if quality == "fast":
        return f"minterpolate=fps={target_fps}:mi_mode=mci:mc_mode=obmc:me_mode=bidir:me=epzs:scd=fdiff"
    return (f"minterpolate=fps={target_fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:me=epzs:vsbmc=1:"
            f"search_param=32:scd=fdiff:scd_threshold=10")


def _rife_frames(src_dir: Path, out_dir: Path, factor: int, binary: str) -> None:
    """Run RIFE `log2(factor)` times, doubling the frame count each pass."""
    cur = src_dir
    passes = max(1, int(round(factor)).bit_length() - 1)
    for k in range(passes):
        nxt = out_dir if k == passes - 1 else Path(tempfile.mkdtemp(prefix="bvs-rife-"))
        nxt.mkdir(parents=True, exist_ok=True)
        proc = subprocess.run([binary, "-i", str(cur), "-o", str(nxt), "-f", "%08d.png"], capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"RIFE failed: {(proc.stderr or proc.stdout)[-800:]}")
        cur = nxt


def retime(source: Path | str, out: Path | str, target_fps: float = 24.0, mode: str = "interpolate",
           source_fps: float | None = None, engine: str = "ffmpeg", quality: str = "high", crf: int = 17,
           prefix: str | None = None) -> dict:
    """Convert an image sequence folder or a video to `target_fps` and write an H.264 MP4.

    For an image sequence, `source_fps` is the rate the frames were rendered for (e.g. 6).
    """
    source, out = Path(source), Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if engine not in ENGINES:
        raise ValueError(f"Unknown engine {engine!r}; choose from {', '.join(ENGINES)}")
    notes: list[str] = []
    is_seq = source.is_dir()
    if is_seq:
        sq = seqmod.find(source, prefix)
        src_fps = source_fps or 6.0
        if source_fps is None:
            notes.append("source_fps not given; assumed 6 fps")
        in_args = seqmod.input_args(sq, src_fps, out.parent)
        src_info = sq.summary()
        length = sq.span() / src_fps
    else:
        meta = ffmpeg.probe(source)
        src_fps = source_fps or ffmpeg.rate(meta["video"].get("avg_frame_rate") or meta["video"].get("r_frame_rate"))
        in_args = ["-i", str(source)]
        length = meta["duration"]
        src_info = {"video": str(source), "fps": src_fps}
    if target_fps <= src_fps and mode != "repeat":
        notes.append(f"target {target_fps} fps is not above source {src_fps} fps; frames are dropped, not invented")
        mode = "repeat"
    used_engine = "ffmpeg"
    tail = ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
            *seqmod.colour_tail(), "-movflags", "+faststart", "-an"]
    even = "pad=ceil(iw/2)*2:ceil(ih/2)*2"
    if mode == "interpolate" and engine == "rife":
        binary = rife_binary()
        factor = target_fps / src_fps
        if not binary:
            notes.append("RIFE requested but rife-ncnn-vulkan is not installed; used FFmpeg minterpolate instead")
        elif abs(factor - round(factor)) > 1e-6 or int(round(factor)) & (int(round(factor)) - 1):
            notes.append(f"RIFE doubles frames; {src_fps}->{target_fps} is not a power-of-two step, "
                         f"so FFmpeg minterpolate was used")
        else:
            work = Path(tempfile.mkdtemp(prefix="bvs-retime-"))
            try:
                frames, inter = work / "in", work / "out"
                frames.mkdir()
                ffmpeg.run([*in_args, "-vf", even, str(frames / "%08d.png")])
                _rife_frames(frames, inter, int(round(factor)), binary)
                ffmpeg.run(["-framerate", f"{target_fps}", "-i", str(inter / "%08d.png"), "-vf", even,
                            "-r", f"{target_fps}", *tail, str(out)])
                used_engine = "rife"
            finally:
                shutil.rmtree(work, ignore_errors=True)
    if used_engine == "ffmpeg":
        # Pad the tail so interpolation covers the last source frame's full display time.
        pad = f"tpad=stop_mode=clone:stop_duration={2 / src_fps:.4f}"
        vf = f"{even},{pad},{filter_for(mode, target_fps, quality)},format=yuv420p"
        ffmpeg.run([*in_args, "-vf", vf, "-r", f"{target_fps}", "-t", f"{length:.4f}", *tail, str(out)])
    meta = ffmpeg.probe(out)
    result = {"video": str(out), "mode": mode, "engine": used_engine, "source_fps": src_fps,
              "target_fps": target_fps, "duration": round(meta["duration"], 3),
              "frames": int(meta["video"].get("nb_frames") or round(meta["duration"] * target_fps)),
              "width": meta["video"]["width"], "height": meta["video"]["height"], "source": src_info, "notes": notes}
    if mode == "interpolate":
        result["warning"] = WARNING
    return result


def compare(source: Path | str, out_dir: Path | str, target_fps: float = 24.0, source_fps: float | None = None,
            prefix: str | None = None) -> dict:
    """Render all three modes side by side so the user can pick per shot."""
    out_dir = Path(out_dir)
    return {m: retime(source, out_dir / f"retime_{m}.mp4", target_fps, m, source_fps, prefix=prefix)
            for m in MODES}
