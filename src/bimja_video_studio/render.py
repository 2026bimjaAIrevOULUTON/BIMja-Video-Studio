"""Render a film recipe to finished MP4s, one per export preset.

Pipeline per preset:
1. Each timeline segment becomes a normalised clip (canvas size, fps, graded, with its
   own overlays animated in segment time).
2. One final pass joins the clips with transitions, adds film-level overlays, the
   progress bar and burned captions, and muxes the normalised audio mix.
Audio (narration, music bed, ducking, loudness) is rendered once and shared.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from . import __version__, audio as audio_mod, captions as cap, ffmpeg, narration as nar, qa, retime as rt, sequence as seqmod
from .graphics import Layer, Painter
from .presets import GRADES, Canvas, canvas as get_canvas, place
from .recipe import (Callout, Dimension, EndCard, Highlight, Logo, LowerThird, North, Note, Opener, Recipe,
                     SequenceSeg, StillSeg, TitleCard, VideoSeg, on_screen_texts)
from .style import denylist, lint_text, theme as get_theme


class RecipeError(ValueError):
    def __init__(self, message: str, findings: list[dict] | None = None):
        super().__init__(message)
        self.findings = findings or []


@dataclass
class SegPlan:
    index: int
    kind: str
    label: str
    duration: float
    start: float = 0.0
    xfade: float = 0.0
    xtype: str = "cut"
    source: dict = field(default_factory=dict)


def _expr_pos(base: int, dist: int, start: float, t_in: float, sign: int) -> str:
    if dist == 0 or t_in <= 0:
        return str(base)
    return f"{base}{'+' if sign > 0 else '-'}{dist}*pow(1-clip((t-{start:.3f})/{t_in:.3f}\\,0\\,1)\\,3)"


def overlay_chain(layers: list[Layer], first_index: int, base: str, fps: float, tag: str) -> tuple[list[str], list[str], str]:
    """Inputs and filters that composite `layers` over the stream labelled `base`."""
    inputs, filters, cur = [], [], base
    for k, L in enumerate(layers):
        idx = first_index + k
        span = max(0.05, L.end - L.start)
        inputs += ["-loop", "1", "-framerate", f"{fps}", "-t", f"{span + 0.05:.3f}", "-i", str(L.path)]
        chain = f"[{idx}:v]format=rgba,setpts=PTS-STARTPTS+{L.start:.3f}/TB"
        if L.anim_in != "none" and L.t_in > 0:
            chain += f",fade=t=in:st={L.start:.3f}:d={L.t_in:.3f}:alpha=1"
        if L.anim_out != "none" and L.t_out > 0:
            chain += f",fade=t=out:st={max(L.start, L.end - L.t_out):.3f}:d={L.t_out:.3f}:alpha=1"
        filters.append(chain + f"[{tag}l{k}]")
        x, y = str(L.x), str(L.y)
        if L.anim_in == "fade_up":
            y = _expr_pos(L.y, L.distance, L.start, L.t_in, +1)
        elif L.anim_in == "slide_left":
            x = _expr_pos(L.x, L.distance, L.start, L.t_in, -1)
        elif L.anim_in == "slide_right":
            x = _expr_pos(L.x, L.distance, L.start, L.t_in, +1)
        nxt = f"[{tag}o{k}]"
        filters.append(f"{cur}[{tag}l{k}]overlay=x={x}:y={y}:eof_action=pass:format=auto:"
                       f"enable='between(t,{L.start:.3f},{L.end:.3f})'{nxt}")
        cur = nxt
    return inputs, filters, cur


class Renderer:
    def __init__(self, recipe: Recipe, base_dir: Path, out_dir: Path, force: bool = False, log=print):
        self.r = recipe
        self.base = Path(base_dir).resolve()
        self.out = Path(out_dir).resolve()
        self.force = force
        self.log = log
        self.warnings: list[str] = []
        self.work = self.out / f".work-{recipe.output.name}"
        self.theme = get_theme(recipe.style.theme, recipe.style.accent)

    # ---------- inputs ----------
    def path(self, p: str) -> Path:
        q = Path(p)
        q = q if q.is_absolute() else (self.base / q)
        if not q.exists():
            raise RecipeError(f"Missing input: {p}")
        return q.resolve()

    def lint(self) -> list[dict]:
        texts = on_screen_texts(self.r)
        found = lint_text(texts, self.r.audience, denylist([self.base]))
        n = self.r.audio.narration
        if n and not n.audio and any(not ln.audio for ln in n.lines):
            found += nar.licence_findings(n.provider, n.voice, self.r.audience)
        return found

    # ---------- planning ----------
    def plan(self) -> list[SegPlan]:
        plans: list[SegPlan] = []
        for i, s in enumerate(self.r.timeline):
            label = s.label or getattr(s, "title", "") or f"{s.type} {i + 1}"
            if isinstance(s, SequenceSeg):
                sq = seqmod.find(self.path(s.path), s.prefix)
                src_dur = sq.span(s.hold_gaps) / s.fps
                a, b = s.trim[0], s.trim[1] if s.trim[1] is not None else src_dur
                b = min(b, src_dur)
                if b - a <= 0.05:
                    raise RecipeError(f"timeline[{i}]: trim leaves no frames")
                dur = (b - a) / s.speed + s.hold
                src = {"sequence": sq.summary(), "trim": [a, b], "width": sq.width, "height": sq.height, "fps": s.fps}
                if sq.missing:
                    self.warnings.append(f"timeline[{i}]: {len(sq.missing)} missing frame(s) "
                                         f"{'held' if s.hold_gaps else 'skipped'}")
            elif isinstance(s, VideoSeg):
                meta = ffmpeg.probe(self.path(s.path))
                a, b = s.trim[0], s.trim[1] if s.trim[1] is not None else meta["duration"]
                b = min(b, meta["duration"])
                if b - a <= 0.05:
                    raise RecipeError(f"timeline[{i}]: trim leaves no footage")
                dur = (b - a) / s.speed + s.hold
                src = {"video": str(self.path(s.path)), "trim": [a, b], "width": meta["video"]["width"],
                       "height": meta["video"]["height"], "has_audio": bool(meta["audio"]),
                       "fps": ffmpeg.rate(meta["video"].get("avg_frame_rate") or meta["video"].get("r_frame_rate"))}
            elif isinstance(s, StillSeg):
                with Image.open(self.path(s.path)) as im:
                    w, h = im.size
                dur = s.duration + s.hold
                src = {"still": str(self.path(s.path)), "width": w, "height": h}
            else:
                dur = s.duration
                src = {}
            plans.append(SegPlan(i, s.type, label, dur, source=src))
        t = 0.0
        for k, p in enumerate(plans):
            if k:
                tr = self.r.timeline[k].transition_in or self.r.transition
                xf = 0.0 if tr.type == "cut" else min(tr.duration, plans[k - 1].duration / 2 - 0.05, p.duration / 2 - 0.05)
                p.xfade, p.xtype = max(0.0, xf), (tr.type if xf > 0 else "cut")
                t = plans[k - 1].start + plans[k - 1].duration - p.xfade
            p.start = t
        return plans

    @staticmethod
    def total(plans: list[SegPlan]) -> float:
        return plans[-1].start + plans[-1].duration

    # ---------- audio ----------
    def narration_track(self, plans: list[SegPlan]) -> tuple[list[tuple[Path, float]], list[dict]]:
        n = self.r.audio.narration
        if not n:
            return [], []
        placed, ledger = [], []
        workdir = self.work / "voice"
        if n.audio:
            f = self.path(n.audio)
            placed.append((f, n.start))
            starts = [ln.at if ln.at is not None else (plans[ln.segment].start + ln.offset if ln.segment is not None else None)
                      for ln in n.lines]
            dur_all = ffmpeg.probe(f)["duration"]
            for k, ln in enumerate(n.lines):
                st = starts[k] if starts[k] is not None else n.start
                nxt = next((x for x in starts[k + 1:] if x is not None), n.start + dur_all)
                ledger.append({"text": ln.text, "caption": ln.caption or ln.text, "start": st,
                               "duration": max(0.5, nxt - st - 0.1), "provider": "file", "real": True})
            return placed, ledger
        cursor = n.start
        for k, ln in enumerate(n.lines):
            spoken = nar.speak(ln.text, n.provider, workdir, n.voice, n.rate, str(self.path(ln.audio)) if ln.audio else None)
            if ln.at is not None:
                st = ln.at
            elif ln.segment is not None:
                if ln.segment >= len(plans):
                    raise RecipeError(f"narration[{k}]: segment {ln.segment} does not exist")
                st = plans[ln.segment].start + ln.offset
            else:
                st = cursor
            if ledger and st < ledger[-1]["start"] + ledger[-1]["duration"] - 0.05:
                self.warnings.append(f"narration[{k}] starts before narration[{k - 1}] ends")
            cursor = st + spoken.duration + 0.35
            placed.append((spoken.path, st))
            ledger.append({"text": ln.text, "caption": ln.caption or ln.text, "start": round(st, 3),
                           "duration": round(spoken.duration, 3), "provider": spoken.provider, "real": spoken.real})
        total = self.total(plans)
        for k, e in enumerate(ledger):
            if e["start"] + e["duration"] > total + 0.05:
                self.warnings.append(f"narration[{k}] runs {e['start'] + e['duration'] - total:.1f}s past the end of the film")
        if any(not e["real"] for e in ledger):
            self.warnings.append("Narration is a timed placeholder (silence); add a voice before delivery")
        return placed, ledger

    def kept_audio(self, plans: list[SegPlan]) -> list[tuple[Path, float, float]]:
        out = []
        for p in plans:
            s = self.r.timeline[p.index]
            if isinstance(s, VideoSeg) and s.keep_audio and p.source.get("has_audio"):
                if s.speed != 1:
                    self.warnings.append(f"timeline[{p.index}]: source audio dropped because speed is not 1")
                    continue
                a, b = p.source["trim"]
                clip = self.work / f"src-audio-{p.index}.wav"
                ffmpeg.run(["-ss", f"{a}", "-t", f"{b - a}", "-i", str(self.path(s.path)), "-vn", "-ac", "2",
                            "-ar", "48000", str(clip)])
                out.append((clip, p.start, -3.0))
        return out

    # ---------- per-segment ----------
    def grade_filter(self, name: str | None) -> str:
        g = name if name is not None else self.r.grade
        if g and g.endswith(".cube"):
            lut = self.path(g)
            shutil.copy(lut, self.work / "grade.cube")
            return "lut3d=file=grade.cube"
        return GRADES.get(g or "none", "")

    def overlay_layers(self, painter: Painter, overlays, to_canvas, duration: float) -> list[Layer]:
        layers: list[Layer] = []
        cv = painter.canvas
        # Highlights dim the picture, so they go underneath every other annotation.
        for o in sorted(overlays, key=lambda o: 0 if isinstance(o, Highlight) else 1):
            s, e = o.at, o.at + o.duration
            if isinstance(o, LowerThird):
                layers += painter.lower_third(s, e, o.title, o.subtitle, o.position)
            elif isinstance(o, Callout):
                layers += painter.callout(s, e, to_canvas(*o.target), o.label, o.side)
            elif isinstance(o, Highlight):
                x0, y0 = to_canvas(o.box[0], o.box[1])
                x1, y1 = to_canvas(o.box[2], o.box[3])
                layers += painter.highlight(s, e, (x0, y0, x1, y1), o.shape, o.dim, o.label)
            elif isinstance(o, Dimension):
                layers += painter.dimension(s, e, to_canvas(*o.a), to_canvas(*o.b), o.text)
            elif isinstance(o, North):
                layers += painter.north(s, e, o.rotation, o.corner)
            elif isinstance(o, Note):
                layers += painter.text_note(s, e, o.text, (o.position[0] * cv.width, o.position[1] * cv.height), plate=o.plate)
            elif isinstance(o, Logo):
                layers += painter.image(s, e, self.path(o.path), o.corner, o.height, o.opacity)
        return [L.clamp(duration) for L in layers]

    def retimed(self, p: SegPlan, s, src_rate: float) -> Path:
        """Trimmed, speed-adjusted and retimed source at its own size, cached across presets."""
        out = self.work / f"retimed-{p.index:03d}.mp4"
        if out.exists():
            return out
        fps = self.r.fps
        a, b = p.source["trim"]
        if isinstance(s, SequenceSeg):
            sq = seqmod.find(self.path(s.path), s.prefix)
            args = seqmod.input_args(sq, s.fps, self.work, s.hold_gaps)
            chain = f"trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS"
        else:
            args = ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(self.path(s.path))]
            chain = "setpts=PTS-STARTPTS"
        if s.speed != 1:
            chain += f",setpts=PTS/{s.speed}"
        chain += (f",pad=ceil(iw/2)*2:ceil(ih/2)*2,tpad=stop_mode=clone:stop_duration={2 / src_rate:.4f},"
                  f"{rt.filter_for(s.retime, fps)},format=yuv420p")
        ffmpeg.run(args + ["-vf", chain, "-t", f"{(b - a) / s.speed:.4f}", "-r", f"{fps}", "-c:v", "libx264",
                           "-preset", "veryfast", "-crf", "10", "-an", str(out)], cwd=self.work)
        note = f"timeline[{p.index}]: {src_rate:g} fps source retimed to {fps:g} fps by {s.retime}"
        if s.retime == "interpolate":
            note += ". " + rt.WARNING
        self.warnings.append(note)
        return out

    def render_segment(self, p: SegPlan, cv: Canvas, painter: Painter, target: Path) -> Path:
        s = self.r.timeline[p.index]
        fps = self.r.fps
        args: list[str] = []
        filters: list[str] = []
        th = self.theme
        if isinstance(s, (Opener, TitleCard, EndCard)):
            bg_img = self.path(s.background_image) if s.background == "image" and s.background_image else None
            base = painter.card_base(s.background, bg_img)
            args += ["-loop", "1", "-framerate", f"{fps}", "-t", f"{p.duration:.3f}", "-i", str(base)]
            filters.append("[0:v]format=yuv420p,setsar=1[base]")
            if isinstance(s, Opener):
                layers = painter.title_stack(0.2, p.duration, s.title, s.subtitle, s.kicker or "")
            elif isinstance(s, TitleCard):
                layers = painter.title_stack(0.15, p.duration, s.title, s.subtitle, s.kicker or "", s.align)
            else:
                layers = painter.end_lines(0.2, p.duration, s.title, s.lines, self.path(s.logo) if s.logo else None)
            layers = [L.clamp(p.duration) for L in layers]
            to_canvas = lambda u, v: (u * cv.width, v * cv.height)  # noqa: E731
        else:
            sw, sh = p.source["width"], p.source["height"]
            pl = place(sw, sh, cv, s.fit, tuple(s.focus))
            src_rate = p.source.get("fps", fps) * s.speed if not isinstance(s, StillSeg) else fps
            retimed_input = src_rate < fps - 0.01 and s.retime != "repeat"
            if retimed_input:
                # Retime once at source size and reuse it for every preset (interpolation is the slow part).
                args += ["-i", str(self.retimed(p, s, src_rate))]
                chain = "[0:v]setpts=PTS-STARTPTS"
            elif isinstance(s, SequenceSeg):
                sq = seqmod.find(self.path(s.path), s.prefix)
                args += seqmod.input_args(sq, s.fps, self.work, s.hold_gaps)
                a, b = p.source["trim"]
                chain = f"[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS"
            elif isinstance(s, VideoSeg):
                a, b = p.source["trim"]
                args += ["-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(self.path(s.path))]
                chain = "[0:v]setpts=PTS-STARTPTS"
            else:
                args += ["-loop", "1", "-framerate", f"{fps}", "-t", f"{s.duration:.3f}", "-i", str(self.path(s.path))]
                chain = "[0:v]setpts=PTS-STARTPTS"
            if s.speed != 1 and not retimed_input:
                chain += f",setpts=PTS/{s.speed}"
            chain += f",fps={fps},format=rgb24"
            W, H = cv.width, cv.height
            if s.fit == "crop":
                filters.append(chain + f",scale={pl.width}:{pl.height}:flags=lanczos,crop={W}:{H}:{-pl.x}:{-pl.y}[framed]")
            elif s.fit == "pad":
                filters.append(chain + f",scale={pl.width}:{pl.height}:flags=lanczos,pad={W}:{H}:{pl.x}:{pl.y}:color={th.ground}[framed]")
            else:
                cover = place(sw, sh, cv, "crop")
                filters.append(chain + "[src]")
                filters.append("[src]split=2[sa][sb]")
                filters.append(f"[sa]scale={cover.width}:{cover.height}:flags=bilinear,crop={W}:{H}:{-cover.x}:{-cover.y},"
                               f"gblur=sigma={max(8, cv.unit * 2.4):.1f},eq=brightness=-0.12:saturation=0.8[bg]")
                filters.append(f"[sb]scale={pl.width}:{pl.height}:flags=lanczos[fg]")
                filters.append(f"[bg][fg]overlay={pl.x}:{pl.y}[framed]")
            post = "[framed]"
            extra = []
            if s.push_in > 0:
                frames = max(2, int(round(p.duration * fps)))
                extra.append(f"zoompan=z='min(1+{s.push_in}*on/{frames}\\,{1 + s.push_in})':x='iw/2-(iw/zoom/2)':"
                             f"y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={fps}")
            if s.hold > 0:
                extra.append(f"tpad=stop_mode=clone:stop_duration={s.hold:.3f}")
            g = self.grade_filter(s.grade)
            if g:
                extra.append(g)
            extra.append("format=yuv420p,setsar=1")
            filters.append(post + ",".join(extra) + "[base]")
            to_canvas = pl.map
            layers = []
            if s.push_in > 0 and any(isinstance(o, (Callout, Highlight, Dimension)) for o in s.overlays):
                note = f"timeline[{p.index}]: push_in moves the picture; annotations are placed on the first frame"
                if note not in self.warnings:
                    self.warnings.append(note)
        layers += self.overlay_layers(painter, s.overlays, to_canvas, p.duration)
        inp, fl, last = overlay_chain(layers, 1, "[base]", fps, f"s{p.index}")
        args += inp
        filters += fl
        filters.append(f"{last}format=yuv420p[vout]")
        ffmpeg.run(args + ["-filter_complex", ";".join(filters), "-map", "[vout]", "-t", f"{p.duration:.3f}",
                           "-r", f"{fps}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-pix_fmt", "yuv420p",
                           "-an", str(target)], cwd=self.work)
        return target

    # ---------- final pass ----------
    def final(self, cv: Canvas, painter: Painter, plans: list[SegPlan], clips: list[Path], mix: Path,
              cues: list[cap.Cue], target: Path) -> None:
        fps = self.r.fps
        args, filters = [], []
        for c in clips:
            args += ["-i", str(c)]
        durs = [ffmpeg.probe(c)["duration"] for c in clips]
        for i in range(len(clips)):
            filters.append(f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={fps},format=yuv420p[c{i}]")
        cur, elapsed = "[c0]", durs[0]
        for i in range(1, len(clips)):
            p = plans[i]
            nxt = f"[j{i}]"
            if p.xtype == "cut" or p.xfade <= 0:
                filters.append(f"{cur}[c{i}]concat=n=2:v=1:a=0{nxt}")
                elapsed += durs[i]
            else:
                xf = min(p.xfade, durs[i - 1] / 2, durs[i] / 2)
                filters.append(f"{cur}[c{i}]xfade=transition={p.xtype}:duration={xf:.3f}:offset={elapsed - xf:.3f}{nxt}")
                elapsed += durs[i] - xf
            cur = nxt
        total = elapsed
        layers = self.overlay_layers(painter, self.r.overlays, lambda u, v: (u * cv.width, v * cv.height), total)
        n = len(clips)
        if self.r.progress_bar:
            h = max(4, round(cv.unit * 0.5))
            args += ["-f", "lavfi", "-i", f"color=c={self.theme.accent}:s={cv.width}x{h}:r={fps}:d={total:.3f}"]
            filters.append(f"{cur}[{n}:v]overlay=x='-W+W*t/{total:.3f}':y=H-h:eof_action=pass[pb]")
            cur = "[pb]"
            n += 1
        inp, fl, cur = overlay_chain(layers, n, cur, fps, "g")
        args += inp
        filters += fl
        n += len(layers)
        if cues and self.r.captions.burn:
            ass = cap.write_ass(cues, self.work / f"captions-{cv.name.replace(':', 'x')}.ass", cv, self.theme,
                                self.r.captions.position)
            filters.append(f"{cur}ass={ass.name}[capd]")
            cur = "[capd]"
        filters.append(f"{cur}format=yuv420p[vout]")
        args += ["-i", str(mix)]
        ffmpeg.run(args + ["-filter_complex", ";".join(filters), "-map", "[vout]", "-map", f"{n}:a",
                           "-t", f"{total:.3f}", "-r", f"{fps}", "-c:v", "libx264", "-preset", self.r.output.x264_preset,
                           "-crf", str(self.r.output.crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
                           "-g", str(int(fps * 2)), *seqmod.colour_tail(), "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                           "-movflags", "+faststart", "-metadata", f"title={self.r.title}",
                           "-metadata", f"comment=BIMja Video Studio {__version__}", str(target)], cwd=self.work)

    # ---------- run ----------
    def render(self) -> dict:
        t0 = time.time()
        findings = self.lint()
        errors = [f for f in findings if f["level"] == "error"]
        if errors and not self.force:
            raise RecipeError("The wording or voice-licence checks failed", findings)
        if self.work.exists():
            shutil.rmtree(self.work)
        self.work.mkdir(parents=True)
        self.out.mkdir(parents=True, exist_ok=True)
        plans = self.plan()
        total = self.total(plans)
        self.log(f"Planned {len(plans)} segments, {total:.1f}s")
        placed, ledger = self.narration_track(plans)
        kept = self.kept_audio(plans)
        mix = self.work / "mix.wav"
        a = self.r.audio
        audio_report = audio_mod.mix(total, mix, placed, self.path(a.music) if a.music else None, a.music_gain_db,
                                     a.music_fade_in, a.music_fade_out, a.duck, a.loudness, a.true_peak, kept)
        outputs = []
        for preset in self.r.presets:
            cv = get_canvas(preset)
            pdir = self.work / cv.name.replace(":", "x")
            pdir.mkdir()
            painter = Painter(cv, self.theme, pdir)
            clips = []
            for p in plans:
                self.log(f"[{cv.name}] segment {p.index + 1}/{len(plans)}: {p.label}")
                clips.append(self.render_segment(p, cv, painter, pdir / f"seg-{p.index:03d}.mp4"))
            cues: list[cap.Cue] = []
            if self.r.captions.from_narration:
                for e in ledger:
                    cues += cap.chunk(e["caption"], e["start"], e["duration"], cv.caption_chars)
            cues += [cap.Cue(ev.at, ev.at + ev.duration, ev.text) for ev in self.r.captions.events]
            cues.sort(key=lambda c: c.start)
            stem = f"{self.r.output.name}_{cv.name.replace(':', 'x')}"
            target = self.out / f"{stem}.mp4"
            self.log(f"[{cv.name}] final pass")
            self.final(cv, painter, plans, clips, mix, cues, target)
            entry = {"preset": cv.name, "video": str(target)}
            if cues and self.r.captions.sidecar:
                entry["captions"] = str(cap.write_srt(cues, self.out / f"{stem}.srt"))
            entry["check"] = qa.check(target, expected_duration=total, loudness_target=a.loudness)
            if self.r.output.contact_sheet:
                times = [min(total - 0.05, p.start + p.duration / 2) for p in plans]
                entry["contact_sheet"] = str(qa.contact_sheet(target, self.out / f"{stem}_contact.png", times))
            outputs.append(entry)
        report = {
            "title": self.r.title, "tool": f"BIMja Video Studio {__version__}", "ffmpeg": ffmpeg.version(),
            "duration": round(total, 3), "fps": self.r.fps, "render_seconds": round(time.time() - t0, 1),
            "recipe_sha256": hashlib.sha256(self.r.model_dump_json().encode()).hexdigest(),
            "segments": [{"index": p.index, "type": p.kind, "label": p.label, "start": round(p.start, 3),
                          "end": round(p.start + p.duration, 3), "transition_in": p.xtype,
                          **({"source": p.source} if p.source else {})} for p in plans],
            "narration": ledger, "audio": audio_report, "outputs": outputs, "lint": findings,
            "warnings": self.warnings,
        }
        (self.out / f"{self.r.output.name}_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        shutil.rmtree(self.work, ignore_errors=True)
        return report


def render(recipe: Recipe, base_dir: Path, out_dir: Path, force: bool = False, log=print) -> dict:
    return Renderer(recipe, base_dir, out_dir, force, log).render()
