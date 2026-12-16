"""Command line: `bvs <command>`. Every command prints JSON so agents can read it."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__, audio, ffmpeg, narration, qa, recipe as recipe_mod, retime as rt, samples, sequence, voices
from .presets import GRADES, PRESETS, TRANSITIONS, canvas
from .render import RecipeError, render
from .style import denylist, lint_text


def _print(obj) -> None:
    print(json.dumps(obj, indent=2, default=str))


def capabilities() -> dict:
    return {
        "version": __version__,
        "ffmpeg": ffmpeg.version() if ffmpeg.available() else None,
        "presets": {k: {"size": f"{c.width}x{c.height}", "use": c.note} for k, c in PRESETS.items()},
        "grades": list(GRADES), "transitions": TRANSITIONS,
        "retime_modes": list(rt.MODES), "retime_warning": rt.WARNING, "rife_installed": bool(rt.rife_binary()),
        "narration_providers": narration.providers(),
        "overlays": ["lower_third", "callout", "highlight", "dimension", "north", "note", "logo"],
        "segments": ["opener", "title", "end_card", "sequence", "video", "still"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="bvs", description="BIMja Video Studio: render sequences into finished films.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("capabilities", help="What this install can do")
    p = sub.add_parser("inspect", help="Describe an image sequence folder")
    p.add_argument("folder"); p.add_argument("--prefix")

    p = sub.add_parser("encode", help="Image sequence to MP4")
    p.add_argument("folder"); p.add_argument("out")
    p.add_argument("--fps", type=float, default=30); p.add_argument("--preset")
    p.add_argument("--fit", default="pad", choices=["pad", "crop"]); p.add_argument("--crf", type=int, default=17)
    p.add_argument("--hold-last", type=float, default=0.0); p.add_argument("--prefix")

    p = sub.add_parser("retime", help="Change frame rate: interpolate (default), blend or repeat")
    p.add_argument("source", help="Image sequence folder or video"); p.add_argument("out")
    p.add_argument("--to", type=float, default=24.0, dest="target"); p.add_argument("--from", type=float, dest="src")
    p.add_argument("--mode", default="interpolate", choices=rt.MODES)
    p.add_argument("--engine", default="ffmpeg", choices=rt.ENGINES)
    p.add_argument("--quality", default="high", choices=["high", "fast"]); p.add_argument("--prefix")
    p.add_argument("--compare", action="store_true", help="Write all three modes into the out folder")

    p = sub.add_parser("render", help="Render a recipe to finished films")
    p.add_argument("recipe"); p.add_argument("--out", default="renders")
    p.add_argument("--force", action="store_true", help="Render even when wording checks report errors")

    p = sub.add_parser("validate", help="Validate a recipe and run wording checks")
    p.add_argument("recipe")

    p = sub.add_parser("lint", help="Check on-screen text for hype words and protected terms")
    p.add_argument("text", nargs="+"); p.add_argument("--audience", default="client", choices=["internal", "client", "public"])

    p = sub.add_parser("check", help="Delivery checks on an MP4")
    p.add_argument("video"); p.add_argument("--duration", type=float); p.add_argument("--loudness", type=float, default=-14)

    p = sub.add_parser("contact", help="Contact sheet of stills")
    p.add_argument("video"); p.add_argument("out"); p.add_argument("--count", type=int, default=8)

    p = sub.add_parser("sample", help="Write a synthetic test image sequence (no client data)")
    p.add_argument("folder"); p.add_argument("--frames", type=int, default=96)
    p.add_argument("--size", default="1920x1080"); p.add_argument("--skip", type=int, nargs="*", default=[])

    p = sub.add_parser("tone-bed", help="Write a synthetic ambient music bed (original, rights-free)")
    p.add_argument("out"); p.add_argument("--seconds", type=float, default=60)

    sub.add_parser("schema", help="Print the recipe JSON schema")
    p = sub.add_parser("voices", help="Free Piper voices and whether each allows client work")
    p.add_argument("action", nargs="?", choices=["list", "download"], default="list")
    p.add_argument("name", nargs="?", default=None, help="e.g. en_US-ljspeech-high")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "capabilities":
            _print(capabilities())
        elif a.cmd == "inspect":
            _print(sequence.find(a.folder, a.prefix).summary())
        elif a.cmd == "encode":
            _print(sequence.encode(a.folder, a.out, a.fps, canvas(a.preset) if a.preset else None, a.fit, a.crf,
                                   hold_last=a.hold_last, prefix=a.prefix))
        elif a.cmd == "retime":
            if a.compare:
                _print(rt.compare(a.source, a.out, a.target, a.src, a.prefix))
            else:
                _print(rt.retime(a.source, a.out, a.target, a.mode, a.src, a.engine, a.quality, prefix=a.prefix))
        elif a.cmd == "render":
            r = recipe_mod.load(a.recipe)
            rep = render(r, Path(a.recipe).resolve().parent, Path(a.out), a.force, log=lambda m: print(m, file=sys.stderr))
            _print({k: rep[k] for k in ("title", "duration", "outputs", "warnings", "lint")})
        elif a.cmd == "validate":
            r = recipe_mod.load(a.recipe)
            findings = lint_text(recipe_mod.on_screen_texts(r), r.audience, denylist([Path(a.recipe).resolve().parent]))
            n = r.audio.narration
            if n and not n.audio and any(not ln.audio for ln in n.lines):
                findings += narration.licence_findings(n.provider, n.voice, r.audience)
            _print({"valid": True, "segments": len(r.timeline), "presets": r.presets, "lint": findings})
        elif a.cmd == "lint":
            _print(lint_text({f"text[{i}]": t for i, t in enumerate(a.text)}, a.audience, denylist()))
        elif a.cmd == "check":
            res = qa.check(a.video, a.duration, a.loudness)
            _print(res)
            return 0 if res["ok"] else 2
        elif a.cmd == "contact":
            d = ffmpeg.probe(a.video)["duration"]
            _print({"contact_sheet": str(qa.contact_sheet(a.video, a.out, [d * (i + 0.5) / a.count for i in range(a.count)]))})
        elif a.cmd == "sample":
            w, h = (int(x) for x in a.size.lower().split("x"))
            _print(samples.make_sequence(a.folder, a.frames, w, h, skip=a.skip))
        elif a.cmd == "tone-bed":
            _print({"music": str(audio.tone_bed(Path(a.out), a.seconds))})
        elif a.cmd == "schema":
            _print(recipe_mod.schema())
        elif a.cmd == "voices":
            if a.action == "download":
                _print(voices.download(a.name or voices.DEFAULT_VOICE))
            else:
                _print({"default": voices.DEFAULT_VOICE, "folder": str(voices.voices_dir()), "voices": voices.catalog()})
    except RecipeError as e:
        _print({"error": str(e), "findings": e.findings})
        return 1
    except (ValueError, FileNotFoundError, RuntimeError, OSError, ffmpeg.FFmpegError) as e:
        _print({"error": str(e)})
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
