#!/usr/bin/env python3
"""Finish a local SDR clip or verified SDR PNG sequence in a fresh job directory."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from verify_render_manifest import verify


def probe(path, *, count_frames=False):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-protocol_whitelist", "file",
        *(["-count_frames"] if count_frames else []),
        "-show_streams", "-of", "json", str(path),
    ])
    streams = json.loads(raw)["streams"]
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    if video is None:
        raise ValueError("Expected a video stream.")
    return video, any(s["codec_type"] == "audio" for s in streams)


def stage_sequence(source, temp):
    manifest = json.loads(source.read_text(encoding="utf-8"))
    result = verify(manifest, source.parent)
    if not result["valid"]:
        raise ValueError("Invalid render manifest: " + ", ".join(result["errors"][:3]))
    for warning in result["warnings"]:
        print(warning, file=sys.stderr)
    # Respect manifest order even when the frame names are not sequential.
    for frame in manifest["frames"]:
        path = (source.parent / frame["image"]).resolve()
        target = temp / f'{frame["index"]:09d}.png'
        try:
            os.link(path, target)
        except OSError:
            shutil.copyfile(path, target)
    rate = (Fraction(manifest["fpsNumerator"], manifest["fpsDenominator"])
            if "fpsNumerator" in manifest else Fraction(str(manifest["fps"])).limit_denominator(100000))
    return ["-framerate", str(rate), "-start_number", "0", "-i", "%09d.png"], manifest["frameCount"], rate


def encode(args, temp, film):
    source = args.input.resolve(strict=True)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-n", "-protocol_whitelist", "file"]
    expected = None
    if source.suffix.lower() == ".json":
        if args.start or args.duration or args.keep_audio:
            raise ValueError("Use the complete PNG sequence. Trim or reuse sound only on movie inputs.")
        inputs, count, rate = stage_sequence(source, temp)
        expected = (count, rate)
        cmd += inputs
    else:
        video, _ = probe(source)
        if (video.get("color_transfer") in {"smpte2084", "arib-std-b67"} or
                video.get("color_primaries") == "bt2020"):
            raise ValueError("Use a deliberate HDR/wide-gamut conversion before this SDR path.")
        if video.get("sample_aspect_ratio", "1:1") not in ("1:1", "N/A"):
            raise ValueError("Convert the source to square pixels before fitting.")
        cmd += ["-ss", str(args.start), "-i", str(source)]
    if args.audio:
        cmd += ["-protocol_whitelist", "file", "-i", str(args.audio.resolve(strict=True))]
    if args.duration is not None:
        cmd += ["-t", str(args.duration)]

    filters = ["pad=ceil(iw/2)*2:ceil(ih/2)*2"]
    if args.size:
        w, h = args.size
        filters = [f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2",
                   f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2", "setsar=1"]
    if args.captions:
        # Never interpolate a caller's filename into the filter expression.
        shutil.copyfile(args.captions, temp / "captions.srt")
        filters.append("subtitles=filename=captions.srt")
    cmd += ["-map", "0:v:0", "-vf", ",".join(filters), "-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if args.audio or args.keep_audio:
        audio_filters = ["apad"]
        if args.lufs is not None:
            audio_filters.insert(0, f"loudnorm=I={args.lufs}:TP=-2:LRA=11")
        cmd += ["-map", "1:a:0" if args.audio else "0:a:0", "-af", ",".join(audio_filters),
                "-shortest", "-c:a", "aac", "-ar", "48000"]
    else:
        cmd += ["-an"]
    cmd += ["-map_metadata", "-1", "-map_chapters", "-1", "-movflags", "+faststart", str(film)]
    subprocess.run(cmd, cwd=temp, check=True)
    return expected


def inspect(film, expected, args):
    video, audio = probe(film, count_frames=True)
    count = int(video["nb_read_frames"])
    size = video["width"], video["height"]
    rate = Fraction(video["avg_frame_rate"])
    if count < 1 or rate <= 0 or audio != bool(args.audio or args.keep_audio):
        raise ValueError("Empty video, invalid frame rate or unexpected audio layout.")
    if args.size and size != args.size:
        raise ValueError("Export dimensions differ from requested size.")
    if expected and (count, rate) != expected:
        raise ValueError("Export frame count or rate differs from the canonical sequence.")
    duration = float(video["duration"])
    if args.duration is not None and abs(duration - args.duration) > 1 / rate + 0.001:
        raise ValueError("Export duration differs from the request by more than one frame.")

    # Decode the delivery, measure its actual AAC levels and sample the encoded pixels.
    decode = ["ffmpeg", "-nostdin", "-hide_banner", "-xerror", "-i", str(film)]
    meter = ["-af", "loudnorm=print_format=json"] if audio else []
    log = subprocess.run(decode + meter + ["-f", "null", "-"], check=True,
                         stderr=subprocess.PIPE, text=True).stderr
    step = max(1, math.ceil(count / 6))
    sheet = f"select='not(mod(n,{step}))',scale=240:-2,tile=3x2"
    subprocess.run(decode + ["-n", "-v", "error", "-vf", sheet, "-frames:v", "1", "-threads", "1",
                             str(film.with_name("contact.png"))], check=True)
    with film.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    report = {"sha256": digest, "frames": count, "width": size[0], "height": size[1],
              "fps": str(rate), "duration": duration, "audio": audio, "captionsBurned": bool(args.captions)}
    if audio:
        levels = json.JSONDecoder().raw_decode(log[log.rindex("{"):])[0]
        report.update(integratedLUFS=levels["input_i"], truePeakDBTP=levels["input_tp"])
    return report


def dimensions(value):
    if not re.fullmatch(r"[0-9]+x[0-9]+", value):
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT.")
    size = tuple(map(int, value.split("x")))
    if any(n <= 0 or n % 2 for n in size):
        raise argparse.ArgumentTypeError("Use positive even dimensions.")
    return size


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path, help="SDR movie or render-manifest.json")
    p.add_argument("--out", type=Path, required=True, help="New job directory")
    p.add_argument("--start", type=float, default=0, help="Source movie in point in seconds")
    p.add_argument("--duration", type=float, help="Movie cut length in seconds")
    p.add_argument("--size", type=dimensions, help="Fit and pad to WIDTHxHEIGHT")
    p.add_argument("--captions", type=Path, help="Burn an output-relative local SRT")
    audio = p.add_mutually_exclusive_group()
    audio.add_argument("--audio", type=Path, help="Use only this approved mix from output time zero")
    audio.add_argument("--keep-audio", action="store_true", help="Keep the movie's first audio track")
    p.add_argument("--lufs", type=float, help="Optional single-pass target with -2 dBTP ceiling")
    args = p.parse_args()
    if not math.isfinite(args.start) or args.start < 0:
        p.error("Use a finite nonnegative start.")
    if args.duration is not None and (not math.isfinite(args.duration) or args.duration <= 0):
        p.error("Use a finite positive duration.")
    if args.lufs is not None and (not -70 <= args.lufs <= -5 or not (args.audio or args.keep_audio)):
        p.error("Select audio and a target from -70 to -5 LUFS.")
    try:
        out = args.out.resolve()
        out.mkdir(parents=True, exist_ok=False)
        film = out / "film.mp4"
        with tempfile.TemporaryDirectory(dir=out) as folder:
            expected = encode(args, Path(folder), film)
        report = inspect(film, expected, args)
        (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report))
    except (OSError, KeyError, ValueError, ZeroDivisionError, subprocess.CalledProcessError) as exc:
        print(f"Finishing failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
