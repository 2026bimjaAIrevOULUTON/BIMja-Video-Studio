"""Audio: narration placement, music bed with ducking, two-pass loudness normalisation."""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import ffmpeg


def measure(path: Path, target: float = -14.0, tp: float = -1.5) -> dict:
    err = ffmpeg.run_stderr(["-i", str(path), "-af", f"loudnorm=I={target}:TP={tp}:LRA=11:print_format=json",
                             "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise ffmpeg.FFmpegError("Could not read loudness measurement")
    return json.loads(m.group(0))


def _f(v) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("-inf")


def mix(total: float, out: Path, narration: list[tuple[Path, float]] | None = None, music: Path | None = None,
        music_gain_db: float = -16.0, fade_in: float = 1.5, fade_out: float = 2.5, duck: bool = True,
        loudness: float = -14.0, true_peak: float = -1.5, extra: list[tuple[Path, float, float]] | None = None) -> dict:
    """Render the final stereo 48 kHz WAV for a film of `total` seconds.

    narration: (file, start seconds) pairs. extra: (file, start, gain dB) for kept source audio.
    """
    narration = narration or []
    extra = extra or []
    args: list[str] = []
    filters: list[str] = []
    idx = 0
    nar_labels = []
    for path, start in narration:
        args += ["-i", str(path)]
        ms = max(0, int(round(start * 1000)))
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[n{idx}]")
        nar_labels.append(f"[n{idx}]")
        idx += 1
    ex_labels = []
    for path, start, gain in extra:
        args += ["-i", str(path)]
        ms = max(0, int(round(start * 1000)))
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,adelay={ms}|{ms}[x{idx}]")
        ex_labels.append(f"[x{idx}]")
        idx += 1
    args += ["-f", "lavfi", "-t", f"{total:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
    base = f"[{idx}:a]"
    idx += 1
    voice = nar_labels + ex_labels
    if voice:
        filters.append("".join(voice) + base + f"amix=inputs={len(voice) + 1}:normalize=0:duration=longest,"
                       f"atrim=0:{total:.3f}[voice]")
    else:
        filters.append(base + "anull[voice]")
    final = "[voice]"
    if music:
        args += ["-stream_loop", "-1", "-i", str(music)]
        fo_start = max(0.0, total - fade_out)
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
                       f"afade=t=in:d={fade_in},afade=t=out:st={fo_start:.3f}:d={fade_out},volume={music_gain_db}dB[mus]")
        idx += 1
        if duck and voice:
            filters.append("[voice]asplit=2[v1][vsc]")
            filters.append("[mus][vsc]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=450:makeup=1[duck]")
            filters.append(f"[v1][duck]amix=inputs=2:normalize=0:duration=first,atrim=0:{total:.3f}[mix]")
        else:
            filters.append(f"[voice][mus]amix=inputs=2:normalize=0:duration=first,atrim=0:{total:.3f}[mix]")
        final = "[mix]"
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = out.with_name(out.stem + "-premix.wav")
    ffmpeg.run(args + ["-filter_complex", ";".join(filters), "-map", final, "-c:a", "pcm_s16le", "-ar", "48000", str(raw)])
    m = measure(raw, loudness, true_peak)
    report = {"measured_input_lufs": _f(m.get("input_i")), "target_lufs": loudness, "normalised": False}
    if _f(m.get("input_i")) < -70:
        raw.replace(out)
        report["note"] = "Silent mix (no narration or music); loudness not normalised."
        return report
    ln = (f"loudnorm=I={loudness}:TP={true_peak}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    ffmpeg.run(["-i", str(raw), "-af", ln + ",aresample=48000", "-c:a", "pcm_s16le", "-ar", "48000", str(out)])
    raw.unlink(missing_ok=True)
    after = measure(out, loudness, true_peak)
    report.update({"normalised": True, "output_lufs": _f(after.get("input_i")), "output_true_peak": _f(after.get("input_tp"))})
    return report


def tone_bed(out: Path, seconds: float = 60.0) -> Path:
    """A quiet synthetic ambient pad (sine partials, slow tremolo) for drafts and tests.

    Generated from scratch here, so it carries no third-party rights. Replace with a
    licensed track for delivery.
    """
    notes = [110.0, 164.81, 220.0, 277.18, 329.63]  # A2 E3 A3 C#4 E4
    args = []
    for f in notes:
        args += ["-f", "lavfi", "-t", f"{seconds}", "-i", f"sine=frequency={f}:sample_rate=48000"]
    chains = [f"[{i}:a]volume={0.22 / (i + 1):.3f},tremolo=f={0.13 + i * 0.07:.2f}:d=0.35[s{i}]" for i in range(len(notes))]
    mixf = "".join(f"[s{i}]" for i in range(len(notes))) + (f"amix=inputs={len(notes)}:normalize=0,lowpass=f=1800,"
                                                              "aecho=0.8:0.7:120|240:0.25|0.18,"
                                                              "aformat=channel_layouts=stereo,"
                                                              f"afade=t=in:d=3,afade=t=out:st={max(0, seconds - 4)}:d=4[bed]")
    out.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg.run(args + ["-filter_complex", ";".join(chains + [mixf]), "-map", "[bed]", "-c:a", "pcm_s16le", str(out)])
    return out
