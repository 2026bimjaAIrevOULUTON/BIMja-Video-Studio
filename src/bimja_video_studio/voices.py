"""Free narration voices: which Piper voice models may be used for client films.

Piper voice models come from the rhasspy/piper-voices collection on Hugging Face. The
collection adds no licence of its own, so each voice carries the terms of the recordings
it was trained on, and a voice fine-tuned from another voice also carries that voice's
terms. This table records what each model card says. "commercial" means the terms allow
client work; "no" means they forbid it; anything not listed is "unverified".

Checked December 2026 against the model cards and dataset licences:
- en_US-ljspeech: LJ Speech, public domain; trained from scratch.
- en_US-lessac: Lessac Blizzard 2013 corpus, whose licence forbids commercial use.
- en_GB-jenny_dioco: Jenny (Dioco) recordings allow commercial use with attribution, but
  the model was fine-tuned from lessac, so it inherits lessac's non-commercial terms.
- en_GB-alan: points to a Mycroft Mimic 3 voice without stating terms.

Piper voices phonemize with espeak-ng (GPL-3.0). Its authors have said they do not know
whether that reaches the generated audio; it is noted, not treated as a block.
"""
from __future__ import annotations

import os
import urllib.request
from dataclasses import dataclass
from pathlib import Path

HF_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"
DEFAULT_VOICE = "en_US-ljspeech-high"


@dataclass(frozen=True)
class Voice:
    name: str
    use: str          # "commercial", "no" or "unverified"
    reason: str
    attribution: str = ""


_FAMILIES = {
    "en_US-ljspeech": Voice("en_US-ljspeech", "commercial",
                            "Trained from scratch on LJ Speech, which is public domain."),
    "en_US-lessac": Voice("en_US-lessac", "no",
                          "Trained on the Lessac Blizzard 2013 corpus, whose licence forbids commercial use."),
    "en_GB-jenny_dioco": Voice("en_GB-jenny_dioco", "no",
                               "Fine-tuned from the lessac voice, which forbids commercial use "
                               "(the Jenny recordings themselves allow it)."),
    "en_GB-alan": Voice("en_GB-alan", "unverified",
                        "The model card points to a Mimic 3 voice without stating its terms."),
}


def family(name: str) -> str:
    """'en_US-ljspeech-high' or '/x/en_US-ljspeech-high.onnx' -> 'en_US-ljspeech'."""
    stem = Path(name).name
    for suffix in (".onnx.json", ".onnx"):
        if stem.endswith(suffix):
            stem = stem[: -len(suffix)]
    parts = stem.split("-")
    return "-".join(parts[:2]) if len(parts) >= 2 else stem


def status(name: str) -> Voice:
    fam = family(name)
    return _FAMILIES.get(fam, Voice(fam, "unverified", "Not in the checked list; read its model card first."))


def voices_dir() -> Path:
    return Path(os.environ.get("BVS_VOICES", Path.home() / ".cache" / "bvs" / "voices"))


def resolve(voice: str) -> Path:
    """Accept a path to a .onnx model or a voice name found in BVS_VOICES."""
    p = Path(voice or DEFAULT_VOICE).expanduser()
    if p.suffix == ".onnx" and p.exists():
        return p
    cand = voices_dir() / f"{p.name}.onnx"
    if cand.exists():
        return cand
    raise FileNotFoundError(
        f"Piper voice {voice or DEFAULT_VOICE!r} not found. Run `bvs voices download {voice or DEFAULT_VOICE}` "
        f"or pass the path to its .onnx file.")


def url_for(name: str) -> str:
    """Hugging Face path for a name like en_US-ljspeech-high (lang_REGION-name-quality)."""
    parts = name.split("-")
    if len(parts) != 3 or "_" not in parts[0]:
        raise ValueError("voice names look like en_US-ljspeech-high")
    region, speaker, quality = parts
    lang = region.split("_")[0]
    return f"{HF_BASE}/{lang}/{region}/{speaker}/{quality}/{name}"


def download(name: str = DEFAULT_VOICE, dest: Path | None = None) -> dict:
    dest = Path(dest) if dest else voices_dir()
    dest.mkdir(parents=True, exist_ok=True)
    base = url_for(name)
    out = {}
    for ext in (".onnx", ".onnx.json"):
        target = dest / f"{name}{ext}"
        if not target.exists():
            tmp = target.with_suffix(target.suffix + ".part")
            with urllib.request.urlopen(base + ext, timeout=300) as resp, open(tmp, "wb") as fh:
                while chunk := resp.read(1 << 20):
                    fh.write(chunk)
            tmp.rename(target)
        out[ext] = str(target)
    s = status(name)
    return {"voice": name, "files": out, "use": s.use, "reason": s.reason}


def catalog() -> list[dict]:
    have = {family(p.name): p for p in voices_dir().glob("*.onnx")} if voices_dir().exists() else {}
    rows = [{"voice": v.name, "use": v.use, "reason": v.reason, "installed": v.name in have}
            for v in _FAMILIES.values()]
    return rows
