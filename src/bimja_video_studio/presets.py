"""Canvas presets, reframing maths and grade presets."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Canvas:
    name: str
    width: int
    height: int
    # Safe area as fractions of width/height: left, top, right, bottom.
    safe: tuple[float, float, float, float]
    caption_chars: int  # characters per caption line
    note: str

    @property
    def unit(self) -> float:
        """Typographic unit: 1/100 of the shorter edge."""
        return min(self.width, self.height) / 100.0

    def safe_box(self) -> tuple[int, int, int, int]:
        l, t, r, b = self.safe
        return (round(self.width * l), round(self.height * t),
                round(self.width * (1 - r)), round(self.height * (1 - b)))


PRESETS: dict[str, Canvas] = {
    "16:9": Canvas("16:9", 1920, 1080, (0.044, 0.078, 0.044, 0.078), 42,
                   "Landscape 1080p for YouTube, LinkedIn, presentations and client review."),
    "9:16": Canvas("9:16", 1080, 1920, (0.065, 0.13, 0.065, 0.21), 30,
                   "Vertical 1080x1920 for Reels, Shorts and TikTok; keeps clear of platform buttons."),
    "4:5": Canvas("4:5", 1080, 1350, (0.06, 0.07, 0.06, 0.09), 34,
                  "Portrait 1080x1350 for LinkedIn and Instagram feed posts."),
    "1:1": Canvas("1:1", 1080, 1080, (0.06, 0.07, 0.06, 0.08), 34, "Square 1080x1080 feed post."),
    "16:9-4k": Canvas("16:9-4k", 3840, 2160, (0.044, 0.078, 0.044, 0.078), 42, "Landscape UHD master."),
}

ALIASES = {"landscape": "16:9", "wide": "16:9", "vertical": "9:16", "reel": "9:16", "portrait": "4:5",
           "feed": "4:5", "square": "1:1", "4k": "16:9-4k", "uhd": "16:9-4k"}


def canvas(name: str) -> Canvas:
    key = ALIASES.get(name.lower(), name)
    if key not in PRESETS:
        raise ValueError(f"Unknown preset {name!r}; choose from {', '.join(PRESETS)}")
    return PRESETS[key]


@dataclass(frozen=True)
class Placement:
    """Where a source frame lands on the canvas after reframing."""
    scale: float
    width: int   # scaled source width (even)
    height: int  # scaled source height (even)
    x: int       # offset of the scaled source on the canvas (may be negative for crop)
    y: int

    def map(self, u: float, v: float) -> tuple[float, float]:
        """Map a point in source-normalised coordinates (0..1) to canvas pixels."""
        return self.x + u * self.width, self.y + v * self.height


def _even(n: float) -> int:
    return max(2, int(round(n / 2.0)) * 2)


def place(src_w: int, src_h: int, cv: Canvas, fit: str, focus: tuple[float, float] = (0.5, 0.5)) -> Placement:
    if fit == "crop":
        s = max(cv.width / src_w, cv.height / src_h)
    else:  # pad, blur, contain
        s = min(cv.width / src_w, cv.height / src_h)
    w, h = _even(src_w * s), _even(src_h * s)
    if fit == "crop":
        fx, fy = focus
        x = int(round(min(0, max(cv.width - w, cv.width / 2 - fx * w))))
        y = int(round(min(0, max(cv.height - h, cv.height / 2 - fy * h))))
    else:
        x, y = (cv.width - w) // 2, (cv.height - h) // 2
    return Placement(s, w, h, x, y)


# Grade presets: plain FFmpeg filter chains (no external LUT files needed).
GRADES: dict[str, str] = {
    "none": "",
    "clean": "eq=contrast=1.04:saturation=1.06:gamma=1.0",
    "daylight": "colorbalance=rs=0.02:gs=0.0:bs=-0.03:rm=0.02:bm=-0.02,eq=contrast=1.05:saturation=1.08",
    "dusk": "colorbalance=rs=-0.02:bs=0.04:rh=0.05:bh=-0.02,eq=contrast=1.06:saturation=0.96:gamma=0.97",
    "presentation": "eq=contrast=1.02:saturation=0.92:brightness=0.01",
    "monochrome": "hue=s=0,eq=contrast=1.08",
}

TRANSITIONS = ["cut", "fade", "fadeblack", "fadewhite", "dissolve", "wipeleft", "wiperight", "wipeup", "wipedown",
               "slideleft", "slideright", "smoothleft", "smoothright", "circleopen", "circleclose", "distance",
               "radial", "zoomin"]
