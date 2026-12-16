"""Narration and voiceover providers.

- placeholder: timed silence from a words-per-second estimate, so a cut can be locked
  before the real voice exists. Reported as a placeholder, never as narration.
- file: your own recordings (one file per line, or one file for the whole film).
- piper: local, offline neural TTS via the `piper` command (installed separately; the
  current piper-tts is GPL-3.0, so it is called as a separate program, never imported).
- edge-tts: Microsoft's free online voices via the `edge-tts` command (LGPL-3.0,
  called as a separate program). Needs internet; output terms are Microsoft's.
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

from . import ffmpeg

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
                  "note": "Offline neural TTS; voice = path to a .onnx voice model. GPL-3.0 program, run separately."},
        "edge-tts": {"available": bool(shutil.which("edge-tts")),
                     "note": "Free Microsoft online voices, e.g. en-GB-SoniaNeural, en-IN-NeerjaNeural, hi-IN-SwaraNeural."},
        "elevenlabs": {"available": bool(os.environ.get("ELEVENLABS_API_KEY")),
                       "note": "Needs your ElevenLabs API key and voice id; billed to your account."},
    }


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
            raise RuntimeError("piper is not installed; install it separately or use another provider")
        if not voice:
            raise ValueError("piper needs voice = path to a .onnx voice model")
        p = workdir / _cache_name("piper", voice, rate, text, ".wav")
        if not p.exists():
            proc = subprocess.run([exe, "--model", voice, "--output_file", str(p)], input=text, text=True,
                                  capture_output=True)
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
