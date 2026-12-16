"""Image sequence detection and encoding.

Handles the naming used by the BIMja render paths:
- Navisworks (BIMja-Rendering-And-viz-platform): frame_00000.png
- Unreal Movie Render Queue (BIMja-Unreal): Shot.0001.png
- Blender: 0001.png, name_0001.png
plus unpadded numbering and gaps (dropped frames).
"""
from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from . import ffmpeg
from .presets import Canvas, place

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".exr", ".webp"}
NUMBERED = re.compile(r"^(?P<prefix>.*?)(?P<num>\d+)(?P<ext>\.[A-Za-z0-9]+)$")


@dataclass
class Sequence:
    folder: Path
    prefix: str
    ext: str
    padding: int          # 0 when numbering is unpadded or inconsistent
    numbers: list[int]
    files: list[Path]
    width: int
    height: int
    missing: list[int] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.files)

    @property
    def first(self) -> int:
        return self.numbers[0]

    @property
    def last(self) -> int:
        return self.numbers[-1]

    @property
    def contiguous(self) -> bool:
        return not self.missing

    def span(self, hold_gaps: bool = True) -> int:
        """Frames on the timeline: holding gaps keeps the original timing."""
        return (self.last - self.first + 1) if hold_gaps else self.count

    def pattern(self) -> str | None:
        if self.padding and self.contiguous:
            return str(self.folder / f"{self.prefix}%0{self.padding}d{self.ext}")
        return None

    def summary(self) -> dict:
        return {"folder": str(self.folder), "pattern": f"{self.prefix}{'#' * max(self.padding, 1)}{self.ext}",
                "frames": self.count, "first": self.first, "last": self.last, "missing": len(self.missing),
                "missing_sample": self.missing[:20], "width": self.width, "height": self.height,
                "padded": bool(self.padding)}


def find(folder: Path | str, prefix: str | None = None) -> Sequence:
    folder = Path(folder)
    if not folder.is_dir():
        raise FileNotFoundError(f"Not a folder: {folder}")
    groups: dict[tuple[str, str], list[tuple[int, Path, int]]] = defaultdict(list)
    for p in folder.iterdir():
        if not p.is_file() or p.suffix.lower() not in IMAGE_EXT:
            continue
        m = NUMBERED.match(p.name)
        if not m:
            continue
        if prefix is not None and m["prefix"] != prefix:
            continue
        groups[(m["prefix"], m["ext"])].append((int(m["num"]), p, len(m["num"])))
    if not groups:
        raise FileNotFoundError(f"No numbered image frames (like frame_00001.png) in {folder}")
    (pre, ext), items = max(groups.items(), key=lambda kv: len(kv[1]))
    items.sort()
    numbers = [n for n, _, _ in items]
    widths = {w for _, _, w in items}
    # Fixed width when every frame name uses the same digit count (works with %0Nd);
    # mixed widths (frame1, frame10) fall back to an explicit concat list.
    padding = widths.pop() if len(widths) == 1 else 0
    seen = set(numbers)
    missing = [n for n in range(numbers[0], numbers[-1] + 1) if n not in seen]
    with Image.open(items[0][1]) as im:
        w, h = im.size
    return Sequence(folder, pre, ext, padding, numbers, [p for _, p, _ in items], w, h, missing)


def write_concat(seq: Sequence, fps: float, target: Path, hold_gaps: bool = True) -> Path:
    """ffconcat list that keeps timing across gaps by holding the previous frame."""
    lines = ["ffconcat version 1.0"]
    by_num = dict(zip(seq.numbers, seq.files))
    frame = 1.0 / fps
    last = None
    order = range(seq.first, seq.last + 1) if hold_gaps else seq.numbers
    for n in order:
        p = by_num.get(n, last)
        if p is None:
            continue
        last = p
        lines.append("file '" + str(p.resolve()).replace("\\", "/").replace("'", "'\\''") + "'")
        lines.append(f"duration {frame:.6f}")
    # The concat demuxer ignores the last duration unless the file is repeated.
    if last is not None:
        lines.append("file '" + str(last.resolve()).replace("\\", "/").replace("'", "'\\''") + "'")
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return target


def input_args(seq: Sequence, fps: float, workdir: Path, hold_gaps: bool = True) -> list[str]:
    pat = seq.pattern()
    if pat:
        return ["-framerate", f"{fps}", "-start_number", str(seq.first), "-i", pat]
    lst = write_concat(seq, fps, workdir / f"{seq.prefix or 'seq'}-frames.ffconcat", hold_gaps)
    return ["-f", "concat", "-safe", "0", "-i", str(lst)]


def colour_tail() -> list[str]:
    return ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


def encode(folder: Path | str, out: Path | str, fps: float = 30, canvas: Canvas | None = None, fit: str = "pad",
           crf: int = 17, x264_preset: str = "slow", hold_last: float = 0.0, hold_gaps: bool = True,
           background: str = "#050507", prefix: str | None = None) -> dict:
    """Encode an image sequence to an H.264 MP4 that plays everywhere."""
    seq = find(folder, prefix)
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    vf = []
    if seq.ext.lower() == ".exr":
        # Linear EXR: convert to display-referred before encoding.
        vf.append("zscale=transfer=bt709:primaries=bt709:matrix=bt709" if "zscale" in ffmpeg.filters()
                  else "format=gbrpf32le,lutrgb=r='pow(val,1/2.2)':g='pow(val,1/2.2)':b='pow(val,1/2.2)'")
    if canvas:
        pl = place(seq.width, seq.height, canvas, fit)
        if fit == "crop":
            vf.append(f"scale={pl.width}:{pl.height}:flags=lanczos,crop={canvas.width}:{canvas.height}:{-pl.x}:{-pl.y}")
        else:
            vf.append(f"scale={pl.width}:{pl.height}:flags=lanczos,"
                      f"pad={canvas.width}:{canvas.height}:{pl.x}:{pl.y}:color={background}")
    else:
        vf.append("pad=ceil(iw/2)*2:ceil(ih/2)*2:color=" + background)
    if hold_last > 0:
        vf.append(f"tpad=stop_mode=clone:stop_duration={hold_last}")
    vf.append("scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
    args = input_args(seq, fps, out.parent, hold_gaps)
    args += ["-vf", ",".join(vf), "-r", f"{fps}", "-c:v", "libx264", "-preset", x264_preset, "-crf", str(crf),
             "-profile:v", "high", "-pix_fmt", "yuv420p", *colour_tail(), "-movflags", "+faststart", "-an", str(out)]
    ffmpeg.run(args)
    meta = ffmpeg.probe(out)
    return {"video": str(out), "bytes": out.stat().st_size, "duration": round(meta["duration"], 3),
            "width": meta["video"]["width"], "height": meta["video"]["height"], "fps": fps,
            "sequence": seq.summary(),
            "notes": ([f"{len(seq.missing)} missing frame(s) held from the previous frame"] if seq.missing and hold_gaps
                      else [])}
