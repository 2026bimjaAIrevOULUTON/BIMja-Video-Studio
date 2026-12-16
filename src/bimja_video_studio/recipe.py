"""The film recipe: a JSON document an agent writes and the renderer executes.

Positions on footage are given in source-normalised coordinates (0..1 across the
render), so a callout stays on the same object when the film is reframed to 9:16.
Positions on cards are canvas-normalised.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .presets import GRADES, PRESETS, TRANSITIONS, ALIASES

Norm = Annotated[float, Field(ge=-0.5, le=1.5)]
Point = tuple[Norm, Norm]
Seconds = Annotated[float, Field(ge=0, le=7200)]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------- overlays ----------------
class OverlayBase(Strict):
    at: Seconds = 0.0
    duration: Annotated[float, Field(gt=0, le=600)] = 3.0


class LowerThird(OverlayBase):
    type: Literal["lower_third"]
    title: str = Field(max_length=120)
    subtitle: str = Field(default="", max_length=160)
    position: Literal["left", "right"] = "left"


class Callout(OverlayBase):
    type: Literal["callout"]
    target: Point
    label: str = Field(max_length=120)
    side: Literal["auto", "left", "right"] = "auto"


class Highlight(OverlayBase):
    type: Literal["highlight"]
    box: tuple[Norm, Norm, Norm, Norm] = Field(description="x0, y0, x1, y1")
    shape: Literal["rect", "ellipse"] = "rect"
    dim: Annotated[float, Field(ge=0, le=0.9)] = 0.45
    label: str = Field(default="", max_length=120)


class Dimension(OverlayBase):
    type: Literal["dimension"]
    a: Point
    b: Point
    text: str = Field(max_length=40)


class North(OverlayBase):
    type: Literal["north"]
    rotation: float = 0.0
    corner: Literal["top-right", "top-left", "bottom-right", "bottom-left"] = "top-right"


class Note(OverlayBase):
    type: Literal["note"]
    text: str = Field(max_length=200)
    position: Point = (0.06, 0.1)
    plate: bool = True


class Logo(OverlayBase):
    type: Literal["logo"]
    path: str
    corner: Literal["top-right", "top-left", "bottom-right", "bottom-left"] = "bottom-right"
    height: Annotated[float, Field(gt=0, le=30)] = 6.0
    opacity: Annotated[float, Field(gt=0, le=1)] = 0.9


Overlay = Annotated[Union[LowerThird, Callout, Highlight, Dimension, North, Note, Logo], Field(discriminator="type")]


class Transition(Strict):
    type: str = "fade"
    duration: Annotated[float, Field(ge=0, le=3)] = 0.6

    @model_validator(mode="after")
    def known(self):
        if self.type not in TRANSITIONS:
            raise ValueError(f"Unknown transition {self.type!r}; choose from {', '.join(TRANSITIONS)}")
        return self


# ---------------- segments ----------------
class SegmentBase(Strict):
    transition_in: Transition | None = Field(default=None, description="How this segment enters; default from recipe")
    overlays: list[Overlay] = Field(default_factory=list)
    label: str = Field(default="", max_length=80, description="Name used in reports and the shot ledger")


class Footage(SegmentBase):
    fit: Literal["pad", "crop", "blur"] = "blur"
    focus: Point = (0.5, 0.5)
    push_in: Annotated[float, Field(ge=0, le=0.3)] = 0.0
    speed: Annotated[float, Field(gt=0.05, le=8)] = 1.0
    trim: tuple[Seconds, Seconds | None] = (0.0, None)
    hold: Annotated[float, Field(ge=0, le=30)] = 0.0
    grade: str | None = None
    retime: Literal["interpolate", "blend", "repeat"] = Field(
        default="interpolate",
        description="How to fill in frames when the source frame rate is below the film's: motion interpolation "
                    "(default; thin parts and fast turns can warp), blend, or repeat")


class SequenceSeg(Footage):
    type: Literal["sequence"]
    path: str
    fps: Annotated[float, Field(gt=0, le=120)] = 24.0
    prefix: str | None = None
    hold_gaps: bool = True


class VideoSeg(Footage):
    type: Literal["video"]
    path: str
    keep_audio: bool = False


class StillSeg(Footage):
    type: Literal["still"]
    path: str
    duration: Annotated[float, Field(gt=0, le=600)] = 4.0


class CardBase(SegmentBase):
    duration: Annotated[float, Field(gt=0.2, le=120)] = 4.0
    background: Literal["grid", "plain", "image"] = "grid"
    background_image: str | None = None


class Opener(CardBase):
    type: Literal["opener"]
    title: str = Field(max_length=120)
    subtitle: str = Field(default="", max_length=200)
    kicker: str = Field(default="", max_length=60)


class TitleCard(CardBase):
    type: Literal["title"]
    title: str = Field(max_length=120)
    subtitle: str = Field(default="", max_length=200)
    kicker: str = Field(default="", max_length=60)
    align: Literal["left", "center"] = "left"


class EndCard(CardBase):
    type: Literal["end_card"]
    title: str = Field(max_length=120)
    lines: list[str] = Field(default_factory=list, max_length=6)
    logo: str | None = None


Segment = Annotated[Union[SequenceSeg, VideoSeg, StillSeg, Opener, TitleCard, EndCard], Field(discriminator="type")]


# ---------------- audio, captions ----------------
class NarrationLine(Strict):
    text: str = Field(min_length=1, max_length=600, description="What the narrator says")
    caption: str | None = Field(default=None, max_length=600, description="On-screen caption if different")
    at: Seconds | None = Field(default=None, description="Absolute start time on the film")
    segment: int | None = Field(default=None, ge=0, description="Or: index of the segment it belongs to")
    offset: Seconds = 0.0
    audio: str | None = Field(default=None, description="Pre-recorded file for this line")


class Narration(Strict):
    provider: Literal["placeholder", "file", "piper", "edge-tts", "elevenlabs"] = Field(
        default="placeholder",
        description="placeholder for drafting; piper (free, offline) for client films; edge-tts internal drafts only")
    voice: str = Field(default="", description="piper: voice name or .onnx path (default en_US-ljspeech-high)")
    rate: str = Field(default="+0%", description="Speaking rate, e.g. +10% faster or -5% slower")
    audio: str | None = Field(default=None, description="One pre-recorded narration file starting at `start`")
    start: Seconds = 0.0
    lines: list[NarrationLine] = Field(default_factory=list)


class Audio(Strict):
    music: str | None = None
    music_gain_db: float = Field(default=-16.0, ge=-60, le=6)
    music_fade_in: float = Field(default=1.5, ge=0, le=20)
    music_fade_out: float = Field(default=2.5, ge=0, le=20)
    duck: bool = True
    narration: Narration | None = None
    loudness: float = Field(default=-14.0, ge=-31, le=-9, description="Integrated LUFS target")
    true_peak: float = Field(default=-1.5, ge=-9, le=0)


class CaptionEvent(Strict):
    text: str = Field(max_length=300)
    at: Seconds
    duration: Annotated[float, Field(gt=0, le=30)]


class Captions(Strict):
    burn: bool = True
    sidecar: bool = True
    from_narration: bool = True
    events: list[CaptionEvent] = Field(default_factory=list)
    position: Literal["bottom", "top"] = "bottom"


class Style(Strict):
    theme: Literal["dark", "light"] = "dark"
    accent: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")


class Output(Strict):
    name: str = Field(default="film", pattern=r"^[A-Za-z0-9._-]{1,80}$")
    crf: Annotated[int, Field(ge=10, le=30)] = 18
    x264_preset: Literal["ultrafast", "veryfast", "faster", "fast", "medium", "slow", "slower"] = "medium"
    contact_sheet: bool = True


class Recipe(Strict):
    title: str = Field(default="", max_length=160)
    audience: Literal["internal", "client", "public"] = "client"
    presets: list[str] = Field(default_factory=lambda: ["16:9"], min_length=1)
    fps: Annotated[float, Field(gt=0, le=60)] = 30.0
    style: Style = Field(default_factory=Style)
    grade: str = "clean"
    transition: Transition = Field(default_factory=Transition)
    timeline: list[Segment] = Field(min_length=1, max_length=200)
    overlays: list[Overlay] = Field(default_factory=list, description="Overlays in absolute film time")
    progress_bar: bool = False
    audio: Audio = Field(default_factory=Audio)
    captions: Captions = Field(default_factory=Captions)
    output: Output = Field(default_factory=Output)

    @model_validator(mode="after")
    def check(self):
        for p in self.presets:
            if ALIASES.get(p.lower(), p) not in PRESETS:
                raise ValueError(f"Unknown preset {p!r}; choose from {', '.join(PRESETS)}")
        grades = [self.grade] + [getattr(s, "grade", None) for s in self.timeline]
        for g in grades:
            if g is not None and g not in GRADES and not str(g).endswith(".cube"):
                raise ValueError(f"Unknown grade {g!r}; use one of {', '.join(GRADES)} or a .cube LUT path")
        return self


def load(source: str | Path | dict) -> Recipe:
    if isinstance(source, dict):
        return Recipe.model_validate(source)
    text = Path(source).read_text(encoding="utf-8")
    return Recipe.model_validate(json.loads(text))


def schema() -> dict:
    return Recipe.model_json_schema()


def on_screen_texts(r: Recipe) -> dict[str, str]:
    """Every string that will be seen or heard, keyed by where it appears."""
    out: dict[str, str] = {"title": r.title, "output.name": r.output.name}
    def overlay_texts(prefix: str, ovs):
        for j, o in enumerate(ovs):
            for f in ("title", "subtitle", "label", "text"):
                v = getattr(o, f, "")
                if v:
                    out[f"{prefix}.overlays[{j}].{f}"] = v
    for i, s in enumerate(r.timeline):
        for f in ("title", "subtitle", "kicker", "label", "path"):
            v = getattr(s, f, "")
            if v:
                out[f"timeline[{i}].{f}"] = str(v)
        for k, line in enumerate(getattr(s, "lines", []) or []):
            out[f"timeline[{i}].lines[{k}]"] = line
        overlay_texts(f"timeline[{i}]", s.overlays)
    overlay_texts("film", r.overlays)
    if r.audio.narration:
        for k, line in enumerate(r.audio.narration.lines):
            out[f"narration[{k}]"] = line.text
            if line.caption:
                out[f"narration[{k}].caption"] = line.caption
    for k, e in enumerate(r.captions.events):
        out[f"captions[{k}]"] = e.text
    return out
