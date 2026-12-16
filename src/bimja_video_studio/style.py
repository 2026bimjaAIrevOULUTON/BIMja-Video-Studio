"""BIMja house style: colours, fonts and on-screen wording checks.

Colours follow the BIMja brand tokens (dark ground, warm ink, crimson accent) kept in
the Linkedin-growth--BIMja repository. Fonts are resolved from the machine; Inter is
preferred and DejaVu or Pillow's built-in face are the fallbacks.
"""
from __future__ import annotations

import functools
import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import ImageFont


def hex_rgb(value: str) -> tuple[int, int, int]:
    v = value.lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


@dataclass(frozen=True)
class Theme:
    ground: str
    surface: str
    ink: str
    muted: str
    line: str
    accent: str
    on_accent: str


THEMES = {
    "dark": Theme("#050507", "#111114", "#f3f0ea", "#a6a3a0", "#25252b", "#e63346", "#ffffff"),
    "light": Theme("#f7f5f2", "#ffffff", "#0a0a0c", "#55524f", "#dcd8d2", "#c4192c", "#ffffff"),
}


def theme(name: str = "dark", accent: str | None = None) -> Theme:
    base = THEMES.get(name, THEMES["dark"])
    if accent:
        return Theme(base.ground, base.surface, base.ink, base.muted, base.line, accent, base.on_accent)
    return base


FONT_QUERIES = {
    "display": ["Inter:style=Bold", "Inter Display:style=Bold", "Poppins:style=Bold", "DejaVu Sans:style=Bold"],
    "semibold": ["Inter:style=SemiBold", "Inter:style=Semi Bold", "Poppins:style=SemiBold", "DejaVu Sans:style=Bold"],
    "regular": ["Inter:style=Regular", "Poppins:style=Regular", "DejaVu Sans:style=Book"],
    "mono": ["DejaVu Sans Mono:style=Book", "IBM Plex Mono", "Consolas"],
}
WINDOWS_FALLBACK = {
    "display": ["segoeuib.ttf", "arialbd.ttf"], "semibold": ["seguisb.ttf", "arialbd.ttf"],
    "regular": ["segoeui.ttf", "arial.ttf"], "mono": ["consola.ttf", "cour.ttf"],
}


@functools.lru_cache(maxsize=None)
def font_path(kind: str) -> str | None:
    env = os.environ.get(f"BVS_FONT_{kind.upper()}")
    if env and Path(env).exists():
        return env
    if shutil.which("fc-match"):
        for query in FONT_QUERIES.get(kind, FONT_QUERIES["regular"]):
            try:
                out = subprocess.run(["fc-match", "-f", "%{file}|%{family}|%{style}", query],
                                     capture_output=True, text=True, timeout=5).stdout
            except (OSError, subprocess.TimeoutExpired):
                break
            path, _, rest = out.partition("|")
            family = query.split(":")[0].lower()
            if path and Path(path).exists() and family.split()[0] in rest.lower():
                return path
    windir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name in WINDOWS_FALLBACK.get(kind, []):
        if (windir / name).exists():
            return str(windir / name)
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/Library/Fonts/Arial.ttf"):
        if Path(p).exists():
            return p
    return None


@functools.lru_cache(maxsize=256)
def font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = font_path(kind)
    if path:
        return ImageFont.truetype(path, max(6, int(size)))
    return ImageFont.load_default(size=max(6, int(size)))


def font_family(kind: str = "semibold") -> str:
    """Family name for libass captions."""
    path = font_path(kind) or ""
    if "Inter" in path:
        return "Inter"
    if "Poppins" in path:
        return "Poppins"
    return "DejaVu Sans"


# Client-facing wording rules: professional, delivery-focused, no hype.
HYPE_WORDS = [
    "shock", "shocking", "reveal", "revealed", "insane", "crazy", "mind-blowing", "mind blowing", "jaw-dropping",
    "unbelievable", "you won't believe", "epic", "game-changer", "game changer", "secret", "hack", "viral",
    "explosive", "jaw dropping", "omg", "wtf", "must see", "must-see", "craziest", "ultimate",
]

_DENYLIST_ENV = "BVS_DENYLIST"


def denylist(extra_dirs: list[Path] | None = None) -> list[str]:
    """Protected terms (client names, NDA project codes) kept OUTSIDE the repository.

    Read from the file named by BVS_DENYLIST, or a `.bvs-denylist` file in the
    workspace or the user's home. One term per line; `#` starts a comment.
    """
    candidates = []
    if os.environ.get(_DENYLIST_ENV):
        candidates.append(Path(os.environ[_DENYLIST_ENV]))
    for d in (extra_dirs or []) + [Path.cwd(), Path.home()]:
        candidates.append(Path(d) / ".bvs-denylist")
    terms: list[str] = []
    for c in candidates:
        if c.is_file():
            for line in c.read_text(encoding="utf-8").splitlines():
                line = line.split("#", 1)[0].strip()
                if line:
                    terms.append(line)
    return sorted(set(terms), key=str.lower)


def lint_text(texts: dict[str, str], audience: str = "client", protected: list[str] | None = None) -> list[dict]:
    """Check on-screen and spoken text. Returns a list of findings.

    Hype words are errors for client and public films and warnings for internal ones.
    Protected terms are errors for public films and warnings otherwise.
    """
    findings = []
    protected = protected or []
    for where, text in texts.items():
        if not text:
            continue
        low = text.lower()
        for word in HYPE_WORDS:
            if re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", low):
                findings.append({"level": "warning" if audience == "internal" else "error", "where": where,
                                 "rule": "wording",
                                 "message": f"'{word}' reads as hype; keep on-screen text delivery-focused"})
        for term in protected:
            if term.lower() in low:
                findings.append({"level": "error" if audience == "public" else "warning", "where": where,
                                 "rule": "protected",
                                 "message": "matches a protected term from the deny list"})
    return findings
