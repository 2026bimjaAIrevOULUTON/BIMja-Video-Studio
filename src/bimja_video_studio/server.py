"""MCP server: the studio's tools for agentic chat clients (Claude Code, Claude Desktop, others).

Every path must sit inside the workspace (env BVS_WORKSPACE, default: the directory the
server starts in), so a prompt cannot make the server read or write elsewhere.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Literal

try:  # MCP Python SDK 1.x
    from mcp.server.fastmcp import FastMCP as _Server
except ImportError:  # MCP Python SDK 2.x renamed FastMCP to MCPServer
    from mcp.server.mcpserver import MCPServer as _Server

from . import cli, ffmpeg, qa, recipe as recipe_mod, retime as rt, samples, sequence
from .presets import canvas
from .render import RecipeError, render
from .style import denylist, lint_text as _lint

mcp = _Server("bimja-video-studio", instructions=(
    "Film tools for BIM renders. Call studio_capabilities first. Paths are relative to the workspace. "
    "Use synthetic or approved footage only, keep client text professional, and get the user's yes before "
    "using a paid voice service."))


def workspace() -> Path:
    return Path(os.environ.get("BVS_WORKSPACE") or os.getcwd()).resolve()


def inside(p: str | Path, must_exist: bool = False) -> Path:
    ws = workspace()
    q = Path(p)
    q = (q if q.is_absolute() else ws / q).resolve()
    if q != ws and ws not in q.parents:
        raise ValueError(f"Path {p} is outside the workspace {ws}")
    if must_exist and not q.exists():
        raise ValueError(f"Not found: {p}")
    return q


def _err(e: Exception) -> dict:
    out: dict[str, Any] = {"error": str(e)}
    if isinstance(e, RecipeError) and e.findings:
        out["findings"] = e.findings
    return out


@mcp.tool()
def studio_capabilities() -> dict:
    """List presets (16:9, 9:16, 4:5...), grades, transitions, overlay types, retime modes and which
    narration providers are installed. Call this first."""
    caps = cli.capabilities()
    caps["workspace"] = str(workspace())
    return caps


@mcp.tool()
def inspect_sequence(folder: str, prefix: str | None = None) -> dict:
    """Describe a rendered image sequence folder: frame count, size, numbering, missing frames."""
    try:
        return sequence.find(inside(folder, True), prefix).summary()
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def sequence_to_mp4(folder: str, out: str, fps: float = 30.0, preset: str | None = None,
                    fit: Literal["pad", "crop"] = "pad", hold_last: float = 0.0, prefix: str | None = None) -> dict:
    """Encode an image sequence (e.g. Navisworks frame_00000.png ...) to an H.264 MP4 that plays
    everywhere. Use retime_sequence first if the frames were rendered at a low frame rate."""
    try:
        return sequence.encode(inside(folder, True), inside(out), fps, canvas(preset) if preset else None, fit,
                               hold_last=hold_last, prefix=prefix)
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def retime_sequence(source: str, out: str, target_fps: float = 24.0,
                    mode: Literal["interpolate", "blend", "repeat"] = "interpolate",
                    source_fps: float | None = None, engine: Literal["ffmpeg", "rife"] = "ffmpeg",
                    compare: bool = False, prefix: str | None = None) -> dict:
    """Turn a low-frame-rate render (e.g. 6 fps) into 24 fps or another rate. `source` is an image
    sequence folder or a video. Modes: interpolate (default, motion interpolation), blend, repeat.
    Interpolation can warp thin parts and fast camera turns; tell the user and offer blend or repeat.
    With compare=true, `out` is a folder and all three modes are written for side-by-side review."""
    try:
        src = inside(source, True)
        if compare:
            return rt.compare(src, inside(out), target_fps, source_fps, prefix)
        return rt.retime(src, inside(out), target_fps, mode, source_fps, engine, prefix=prefix)
    except Exception as e:  # noqa: BLE001
        return _err(e)


def _load(recipe: dict | str) -> tuple[recipe_mod.Recipe, Path]:
    if isinstance(recipe, str):
        path = inside(recipe, True)
        return recipe_mod.load(path), path.parent
    return recipe_mod.load(recipe), workspace()


@mcp.tool()
def recipe_schema() -> dict:
    """JSON schema of a film recipe (timeline of cards and footage, overlays, narration, captions, presets)."""
    return recipe_mod.schema()


@mcp.tool()
def validate_recipe(recipe: dict | str) -> dict:
    """Validate a recipe (object or path to a .json file) and run the wording checks (hype words,
    protected project terms from the deny list) without rendering."""
    try:
        r, base = _load(recipe)
        findings = _lint(recipe_mod.on_screen_texts(r), r.audience, denylist([base, workspace()]))
        return {"valid": True, "segments": len(r.timeline), "presets": r.presets, "lint": findings}
    except Exception as e:  # noqa: BLE001
        return {"valid": False, **_err(e)}


@mcp.tool()
def render_film(recipe: dict | str, out_dir: str = "renders", force: bool = False) -> dict:
    """Render a recipe to finished MP4s (one per preset) with SRT captions, a contact sheet and a
    report. Relative paths in an inline recipe resolve against the workspace. Wording errors stop
    the render unless force=true; only use force when the user has read the findings and agrees."""
    try:
        r, base = _load(recipe)
        if not isinstance(recipe, str):
            keep = inside(Path(out_dir) / f"{r.output.name}_recipe.json")
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_text(json.dumps(recipe, indent=2), encoding="utf-8")
        rep = render(r, base, inside(out_dir), force, log=lambda m: None)
        return {k: rep[k] for k in ("title", "duration", "outputs", "narration", "warnings", "lint", "render_seconds")}
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def check_video(video: str, expected_duration: float | None = None, loudness_target: float = -14.0) -> dict:
    """Delivery checks on an MP4: codec, pixel format, size, duration, loudness and true peak."""
    try:
        return qa.check(inside(video, True), expected_duration, loudness_target)
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def contact_sheet(video: str, out: str, count: int = 8) -> dict:
    """Write a labelled grid of stills from a video for quick visual review."""
    try:
        v = inside(video, True)
        d = ffmpeg.probe(v)["duration"]
        return {"contact_sheet": str(qa.contact_sheet(v, inside(out), [d * (i + 0.5) / count for i in range(count)]))}
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def make_sample_sequence(folder: str, frames: int = 96, width: int = 1920, height: int = 1080) -> dict:
    """Write a synthetic orbit image sequence (abstract massing, no client data) for testing recipes."""
    try:
        return samples.make_sequence(inside(folder), frames, width, height)
    except Exception as e:  # noqa: BLE001
        return _err(e)


@mcp.tool()
def lint_text(texts: list[str], audience: Literal["internal", "client", "public"] = "client") -> list[dict]:
    """Check on-screen or spoken text for hype words and protected project terms before rendering."""
    return _lint({f"text[{i}]": t for i, t in enumerate(texts)}, audience, denylist([workspace()]))


@mcp.tool()
def list_voices() -> dict:
    """Free Piper voices for narration, whether each allows client work, and which are installed.
    The default for client films is en_US-ljspeech-high (public-domain recordings)."""
    from . import voices
    return {"default": voices.DEFAULT_VOICE, "folder": str(voices.voices_dir()), "voices": voices.catalog()}


@mcp.tool()
def download_voice(name: str = "en_US-ljspeech-high") -> dict:
    """Download a free Piper voice model (about 60-110 MB) from the piper-voices collection into the
    voices folder. Reports whether the voice's terms allow client work."""
    from . import voices
    try:
        return voices.download(name)
    except Exception as e:  # noqa: BLE001
        return _err(e)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
