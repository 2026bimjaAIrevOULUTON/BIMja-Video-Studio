"""Narration and voiceover providers.

- placeholder: timed silence from a words-per-second estimate, so a cut can be locked
  before the real voice exists. Reported as a placeholder, never as narration.
- file: your own recordings (one file per line, or one file for the whole film).
- piper: the free default for client films. Local, offline neural TTS via the `piper`
  command (pip install piper-tts; GPL-3.0, so it is run as a separate program, never
  imported). voice = a name such as en_US-ljspeech-high found in BVS_VOICES, or a path
  to a .onnx model. Which voices allow client work is recorded in voices.py.
- edge-tts: Microsoft's online read-aloud voices via the unofficial `edge-tts` client.
  Microsoft publishes no licence for using that service outside the Edge browser, so it
  is for internal drafts only; client and public films refuse it.
- elevenlabs: ElevenLabs API with your own key in ELEVENLABS_API_KEY. Paid per character
  and licensed by your ElevenLabs plan.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from . import ffmpeg, voices as voice_mod

WORDS_PER_SECOND = 2.6


@dataclass
class Spoken:
    text: str
    path: Path
    duration: float
    provider: str
    real: bool


def estimate(text: str) -> float:
    return max(1.2, len(text.split()) / WORDS_PER_SECOND + 0.3)


def _silence(path: Path, seconds: float) -> Path:
    ffmpeg.run(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", f"{seconds:.3f}", "-c:a", "pcm_s16le", str(path)])
    return path


def _duration(path: Path) -> float:
    return ffmpeg.probe(path)["duration"]


def providers() -> dict[str, dict]:
    return {
        "placeholder": {"available": True, "note": "Timed silence for locking the cut; replace before delivery."},
        "file": {"available": True, "note": "Your own recorded lines."},
        "piper": {"available": bool(shutil.which(os.environ.get("BVS_PIPER", "piper"))),
                  "note": f"Free, offline; default for client films. Default voice {voice_mod.DEFAULT_VOICE} "
                          "(public-domain recordings). See `bvs voices`.",
                  "voices": voice_mod.catalog()},
        "edge-tts": {"available": bool(shutil.which("edge-tts")),
                     "note": "Free Microsoft online voices for internal drafts only; no published licence "
                             "for client use, so client and public films refuse it."},
        "elevenlabs": {"available": bool(os.environ.get("ELEVENLABS_API_KEY")),
                       "note": "Needs your ElevenLabs API key and voice id; billed to your account."},
    }


def length_scale(rate: str) -> float:
    """'+10%' (faster) -> 0.909; Piper's length scale is the inverse of speaking rate."""
    r = (rate or "+0%").strip().rstrip("%")
    try:
        pct = float(r)
    except ValueError:
        raise ValueError(f"rate looks like +10% or -5%, got {rate!r}") from None
    return 1.0 / max(0.5, min(2.0, 1.0 + pct / 100.0))


def licence_findings(provider: str, voice: str, audience: str) -> list[dict]:
    """Whether the chosen voice may be used for this audience."""
    out = []
    client = audience in ("client", "public")
    if provider == "edge-tts":
        out.append({"level": "error" if client else "warning", "where": "audio.narration", "rule": "voice-licence",
                    "message": "edge-tts uses Microsoft's read-aloud service, which has no published licence for "
                               "client work; use piper for client and public films"})
    elif provider == "piper":
        v = voice_mod.status(voice or voice_mod.DEFAULT_VOICE)
        if v.use == "no":
            out.append({"level": "error" if client else "warning", "where": "audio.narration", "rule": "voice-licence",
                        "message": f"{v.name}: {v.reason} Use {voice_mod.DEFAULT_VOICE} for client films"})
        elif v.use == "unverified":
            out.append({"level": "warning", "where": "audio.narration", "rule": "voice-licence",
                        "message": f"{v.name}: {v.reason}"})
    return out


def _cache_name(provider: str, voice: str, rate: str, text: str, ext: str) -> str:
    h = hashlib.sha256(json.dumps([provider, voice, rate, text]).encode()).hexdigest()[:16]
    return f"vo-{provider}-{h}{ext}"


def speak(text: str, provider: str, workdir: Path, voice: str = "", rate: str = "+0%", audio: str | None = None) -> Spoken:
    workdir.mkdir(parents=True, exist_ok=True)
    if audio or provider == "file":
        if not audio:
            raise ValueError("provider 'file' needs an audio path for every line")
        p = Path(audio)
        if not p.exists():
            raise FileNotFoundError(f"Narration file not found: {p}")
        return Spoken(text, p, _duration(p), "file", True)
    if provider == "placeholder":
        p = workdir / _cache_name("placeholder", "", "", text, ".wav")
        if not p.exists():
            _silence(p, estimate(text))
        return Spoken(text, p, _duration(p), "placeholder", False)
    if provider == "piper":
        exe = os.environ.get("BVS_PIPER", "piper")
        if not shutil.which(exe):
            raise RuntimeError("piper is not installed (pip install piper-tts) or set BVS_PIPER")
        model = voice_mod.resolve(voice)
        p = workdir / _cache_name("piper", str(model), rate, text, ".wav")
        if not p.exists():
            cmd = [exe, "--model", str(model), "--output_file", str(p),
                   "--length_scale", f"{length_scale(rate):.3f}", "--sentence_silence", "0.25"]
            proc = subprocess.run(cmd, input=text, text=True, capture_output=True)
            if proc.returncode != 0 or not p.exists():
                raise RuntimeError(f"piper failed: {proc.stderr[-400:]}")
        return Spoken(text, p, _duration(p), "piper", True)
    if provider == "edge-tts":
        if not shutil.which("edge-tts"):
            raise RuntimeError("edge-tts is not installed (pip install edge-tts)")
        voice = voice or "en-GB-SoniaNeural"
        p = workdir / _cache_name("edge", voice, rate, text, ".mp3")
        if not p.exists():
            cmd = ["edge-tts", "--voice", voice, f"--rate={rate}", "--text", text, "--write-media", str(p)]
            proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
            if proxy:
                cmd += ["--proxy", proxy]
            proc = subprocess.run(cmd, capture_output=True, text=True)
            if proc.returncode != 0 or not p.exists() or p.stat().st_size == 0:
                raise RuntimeError(f"edge-tts failed: {(proc.stderr or '').strip()[-300:]}")
        return Spoken(text, p, _duration(p), "edge-tts", True)
    if provider == "elevenlabs":
        key = os.environ.get("ELEVENLABS_API_KEY")
        if not key:
            raise RuntimeError("Set ELEVENLABS_API_KEY to use ElevenLabs (billed to your account)")
        if not voice:
            raise ValueError("elevenlabs needs voice = an ElevenLabs voice id")
        model = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")
        p = workdir / _cache_name("elevenlabs", voice + model, rate, text, ".mp3")
        if not p.exists():
            req = urllib.request.Request(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                data=json.dumps({"text": text, "model_id": model}).encode(),
                headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
                method="POST")
            with urllib.request.urlopen(req, timeout=120) as resp:
                p.write_bytes(resp.read())
        return Spoken(text, p, _duration(p), "elevenlabs", True)
    raise ValueError(f"Unknown narration provider {provider!r}")
