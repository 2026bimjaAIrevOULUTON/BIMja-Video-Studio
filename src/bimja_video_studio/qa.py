"""Delivery checks: does the file play everywhere, is it the right length and loudness."""
from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw

from . import audio, ffmpeg
from .style import font


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def check(path: Path | str, expected_duration: float | None = None, loudness_target: float | None = -14.0,
          tolerance: float = 0.25) -> dict:
    """Probe a delivered MP4 and return findings. `ok` is False when a delivery rule fails."""
    path = Path(path)
    meta = ffmpeg.probe(path)
    v, a = meta["video"] or {}, meta["audio"] or {}
    problems: list[str] = []
    notes: list[str] = []
    if v.get("codec_name") != "h264":
        problems.append(f"video codec is {v.get('codec_name')}, expected h264")
    if v.get("pix_fmt") != "yuv420p":
        problems.append(f"pixel format is {v.get('pix_fmt')}, expected yuv420p for broad playback")
    w, h = v.get("width", 0), v.get("height", 0)
    if w % 2 or h % 2:
        problems.append(f"odd frame size {w}x{h}")
    if expected_duration is not None and abs(meta["duration"] - expected_duration) > tolerance:
        problems.append(f"duration {meta['duration']:.2f}s differs from planned {expected_duration:.2f}s")
    result = {
        "ok": True, "file": str(path), "bytes": path.stat().st_size, "sha256": sha256(path),
        "duration": round(meta["duration"], 3), "width": w, "height": h,
        "fps": round(ffmpeg.rate(v.get("avg_frame_rate") or v.get("r_frame_rate")), 3),
        "video_codec": v.get("codec_name"), "profile": v.get("profile"), "pix_fmt": v.get("pix_fmt"),
        "colour": {k: v.get(k) for k in ("color_space", "color_transfer", "color_primaries")},
        "audio_codec": a.get("codec_name"), "sample_rate": a.get("sample_rate"), "channels": a.get("channels"),
    }
    if not a:
        notes.append("no audio stream")
    elif loudness_target is not None:
        raw = audio.measure(path)
        m = {"input_i": audio._f(raw.get("input_i")), "input_tp": audio._f(raw.get("input_tp"))}
        result["loudness"] = {"integrated_lufs": m["input_i"], "true_peak_dbtp": m["input_tp"]}
        if m["input_i"] < -70:
            notes.append("audio track is silent")
        elif abs(m["input_i"] - loudness_target) > 1.5:
            problems.append(f"loudness {m['input_i']:.1f} LUFS, target {loudness_target:.1f}")
        if m["input_i"] >= -70 and m["input_tp"] > -0.5:
            problems.append(f"true peak {m['input_tp']:.1f} dBTP is too hot")
    result["problems"], result["notes"], result["ok"] = problems, notes, not problems
    return result


def frame(path: Path, t: float, out: Path, width: int | None = None) -> Path:
    vf = [f"scale={width}:-2"] if width else []
    ffmpeg.run(["-ss", f"{max(0.0, t):.3f}", "-i", str(path), "-frames:v", "1", *(["-vf", ",".join(vf)] if vf else []),
                str(out)])
    return out


def contact_sheet(path: Path | str, out: Path | str, times: list[float] | None = None, columns: int = 4,
                  thumb: int = 480) -> Path:
    """A labelled grid of stills for quick review."""
    path, out = Path(path), Path(out)
    dur = ffmpeg.probe(path)["duration"]
    if not times:
        n = 8
        times = [dur * (i + 0.5) / n for i in range(n)]
    times = [min(max(0.0, t), max(0.0, dur - 0.05)) for t in times]
    tmp = out.parent / f".{out.stem}-frames"
    tmp.mkdir(parents=True, exist_ok=True)
    stills = []
    for i, t in enumerate(times):
        f = frame(path, t, tmp / f"f{i:03d}.png", thumb)
        with Image.open(f) as im:
            stills.append((t, im.convert("RGB").copy()))
    tw = thumb
    th = max(s[1].height for s in stills)
    columns = min(columns, len(stills))
    rows = (len(stills) + columns - 1) // columns
    gap, label = 12, 28
    sheet = Image.new("RGB", (columns * tw + (columns + 1) * gap, rows * (th + label) + (rows + 1) * gap), (5, 5, 7))
    d = ImageDraw.Draw(sheet)
    f = font("mono", 16)
    for i, (t, im) in enumerate(stills):
        r, c = divmod(i, columns)
        x, y = gap + c * (tw + gap), gap + r * (th + label + gap)
        sheet.paste(im, (x, y + (th - im.height) // 2))
        d.text((x, y + th + 6), f"{int(t // 60):02d}:{t % 60:05.2f}", font=f, fill=(166, 163, 160))
    sheet.save(out)
    for p in tmp.iterdir():
        p.unlink()
    tmp.rmdir()
    return out
