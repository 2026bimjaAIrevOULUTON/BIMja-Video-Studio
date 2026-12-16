"""Thin, shell-free wrappers around ffmpeg and ffprobe."""
from __future__ import annotations

import functools
import json
import os
import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


def ffmpeg_bin() -> str:
    return os.environ.get("BVS_FFMPEG") or os.environ.get("FFMPEG") or "ffmpeg"


def ffprobe_bin() -> str:
    explicit = os.environ.get("BVS_FFPROBE") or os.environ.get("FFPROBE")
    if explicit:
        return explicit
    ff = ffmpeg_bin()
    if os.path.sep in ff:
        candidate = Path(ff).with_name(Path(ff).name.replace("ffmpeg", "ffprobe"))
        if candidate.exists():
            return str(candidate)
    return "ffprobe"


def available() -> bool:
    return shutil.which(ffmpeg_bin()) is not None and shutil.which(ffprobe_bin()) is not None


def run(args: list[str], *, cwd: Path | None = None, capture: bool = False) -> str:
    """Run ffmpeg with an argument list (never a shell string)."""
    argv = [ffmpeg_bin(), "-hide_banner", "-nostdin", "-y", "-loglevel", "error", *args]
    proc = subprocess.run(argv, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or "").strip()[-1500:]
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {tail}")
    return proc.stderr if capture else ""


def run_stderr(args: list[str]) -> str:
    """Run ffmpeg at info log level and return stderr (for loudness measurement)."""
    argv = [ffmpeg_bin(), "-hide_banner", "-nostdin", "-y", *args]
    proc = subprocess.run(argv, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {(proc.stderr or '')[-1500:]}")
    return proc.stderr


def probe(path: Path | str) -> dict:
    argv = [ffprobe_bin(), "-v", "error", "-show_entries",
            "format=duration,format_name,bit_rate:stream=index,codec_type,codec_name,profile,width,height,"
            "pix_fmt,r_frame_rate,avg_frame_rate,nb_frames,duration,sample_rate,channels,color_space,"
            "color_transfer,color_primaries",
            "-of", "json", str(path)]
    proc = subprocess.run(argv, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(f"ffprobe failed for {path}: {proc.stderr.strip()[-500:]}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or (video or {}).get("duration") or 0)
    return {"duration": duration, "format": fmt.get("format_name"), "video": video, "audio": audio}


def rate(value: str | None) -> float:
    if not value or value in ("0/0",):
        return 0.0
    if "/" in value:
        n, d = value.split("/", 1)
        return float(n) / float(d) if float(d) else 0.0
    return float(value)


@functools.lru_cache(maxsize=1)
def version() -> str:
    try:
        out = subprocess.run([ffmpeg_bin(), "-version"], capture_output=True, text=True).stdout
        return out.splitlines()[0] if out else "unknown"
    except OSError:
        return "not found"


@functools.lru_cache(maxsize=1)
def filters() -> frozenset[str]:
    try:
        out = subprocess.run([ffmpeg_bin(), "-hide_banner", "-filters"], capture_output=True, text=True).stdout
    except OSError:
        return frozenset()
    names = set()
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and len(parts[0]) == 3 and "->" in parts[2]:
            names.add(parts[1])
    return frozenset(names)


def escape_filter_path(path: Path | str) -> str:
    """Escape a path for use inside a filtergraph option (subtitles=..., lut3d=...)."""
    s = str(Path(path).resolve()).replace("\\", "/")
    for ch in (":", "'", ",", "[", "]", ";"):
        s = s.replace(ch, "\\" + ch)
    return s
