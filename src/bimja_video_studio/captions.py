"""Caption timing, SRT sidecars and ASS files for burned-in captions."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .presets import Canvas
from .style import Theme, font_family, hex_rgb


@dataclass
class Cue:
    start: float
    end: float
    text: str  # may contain \n


def chunk(text: str, start: float, duration: float, max_chars: int, max_lines: int = 2) -> list[Cue]:
    """Split one spoken line into readable cues, timed by character share."""
    words = text.split()
    lines, line = [], ""
    for w in words:
        trial = (line + " " + w).strip()
        if len(trial) <= max_chars or not line:
            line = trial
        else:
            lines.append(line)
            line = w
    if line:
        lines.append(line)
    groups = ["\n".join(lines[i:i + max_lines]) for i in range(0, len(lines), max_lines)]
    total = sum(len(g) for g in groups) or 1
    cues, t = [], start
    for g in groups:
        d = duration * len(g) / total
        cues.append(Cue(t, t + d, g))
        t += d
    return cues


def _ts(t: float, sep: str = ",") -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def write_srt(cues: list[Cue], path: Path) -> Path:
    blocks = [f"{i}\n{_ts(c.start)} --> {_ts(c.end)}\n{c.text}\n" for i, c in enumerate(cues, 1)]
    path.write_text("\n".join(blocks), encoding="utf-8")
    return path


def _ass_colour(hex_colour: str, alpha: float = 1.0) -> str:
    r, g, b = hex_rgb(hex_colour)
    a = int(round((1 - alpha) * 255))
    return f"&H{a:02X}{b:02X}{g:02X}{r:02X}"


def _ass_ts(t: float) -> str:
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def write_ass(cues: list[Cue], path: Path, cv: Canvas, th: Theme, position: str = "bottom") -> Path:
    size = round(cv.unit * (3.05 if cv.width >= cv.height else 4.2))
    l, t, r, b = cv.safe_box()
    margin_v = (cv.height - b) if position == "bottom" else t
    align = 2 if position == "bottom" else 8
    style = (f"Style: Caption,{font_family('semibold')},{size},{_ass_colour(th.ink)},{_ass_colour(th.ink)},"
             f"{_ass_colour(th.ground, 0.72)},{_ass_colour(th.ground, 0.72)},-1,0,0,0,100,100,0,0,3,"
             f"{max(4, round(size * 0.28))},0,{align},{l},{cv.width - r},{margin_v},1")
    head = ("[Script Info]\nScriptType: v4.00+\nWrapStyle: 2\nScaledBorderAndShadow: yes\n"
            f"PlayResX: {cv.width}\nPlayResY: {cv.height}\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
            "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
            "Alignment, MarginL, MarginR, MarginV, Encoding\n" + style + "\n\n[Events]\n"
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    events = []
    for c in cues:
        text = c.text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", "\\N")
        events.append(f"Dialogue: 0,{_ass_ts(c.start)},{_ass_ts(c.end)},Caption,,0,0,0,,{{\\fad(120,120)}}{text}")
    path.write_text(head + "\n".join(events) + "\n", encoding="utf-8")
    return path
