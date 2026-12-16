#!/usr/bin/env python3
"""Verify recorded render evidence and local PNG integrity; never render or fetch."""
import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import re
import struct
import sys
from urllib.parse import parse_qsl, unquote, urlsplit
import warnings as warning_control
import zlib

SCHEMA = "bimja-render-manifest@1"
RENDERERS = {"webgl-reference", "webgpu-raster", "webgpu-path",
             "blender-cycles", "deterministic-html"}
CONTENT_KINDS = {"bimja-model", "offline-model", "illustrative-graphics", "mixed"}
HASH = re.compile(r"sha256:[0-9a-fA-F]{64}\Z")
DEFAULT_MAX_PIXELS = 100_000_000
SCOPE = ("Recorded evidence and local file integrity only. This does not verify the "
         "actual engine, model provenance, visual quality, or GPU determinism.")


def positive_int(value):
    return type(value) is int and value > 0


class EvidenceError(ValueError):
    """Controlled error text that contains no caller-supplied content."""


def has_credentials(value):
    if isinstance(value, dict):
        return any(has_credentials(v) for v in value.values())
    if isinstance(value, list):
        return any(has_credentials(v) for v in value)
    if isinstance(value, str) and "://" in value:
        try:
            u = urlsplit(value)
            secret_keys = {"token", "access_token", "api_key", "apikey", "authorization",
                           "password", "signature", "sig", "client_secret", "auth",
                           "x-amz-signature", "x-goog-signature", "x-amz-credential"}
            return (u.username is not None or u.password is not None or
                    any(k.lower() in secret_keys for k, _ in parse_qsl(u.query + "&" + u.fragment)))
        except ValueError:
            return True
    return False


def local_image(root, name):
    if not isinstance(name, str) or not name or "\\" in name or "\x00" in name:
        raise EvidenceError("image must be a relative POSIX PNG path")
    decoded = unquote(name)
    p = PurePosixPath(decoded)
    if p.is_absolute() or ".." in p.parts or ":" in decoded or p.suffix.lower() != ".png":
        raise EvidenceError("image path is absolute, traverses directories, or is not PNG")
    resolved = (root / name).resolve()
    if not resolved.is_relative_to(root):
        raise EvidenceError("image path escapes root through a symlink")
    if not resolved.is_file():
        raise EvidenceError("frame file is missing or not a regular file")
    return resolved


def png_dimensions(path):
    """Check every chunk's CRC, structural boundaries, and standard IHDR fields."""
    with path.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise EvidenceError("invalid PNG signature")
        dimensions = None
        seen_data = False
        ended_data = False
        seen_palette = False
        color = None
        while True:
            header = f.read(8)
            if len(header) != 8:
                raise EvidenceError("truncated PNG or missing IEND")
            length, kind = struct.unpack(">I4s", header)
            if length > 0x7fffffff or not re.fullmatch(rb"[A-Za-z]{4}", kind):
                raise EvidenceError("invalid PNG chunk header")
            if dimensions is None and (kind != b"IHDR" or length != 13):
                raise EvidenceError("PNG must start with a 13-byte IHDR")
            if kind == b"IHDR" and dimensions is not None:
                raise EvidenceError("duplicate PNG IHDR")
            crc, left, body = zlib.crc32(kind), length, bytearray()
            while left:
                data = f.read(min(left, 1024 * 1024))
                if not data:
                    raise EvidenceError("truncated PNG chunk")
                crc = zlib.crc32(data, crc)
                if kind == b"IHDR":
                    body.extend(data)
                left -= len(data)
            checksum = f.read(4)
            if len(checksum) != 4 or struct.unpack(">I", checksum)[0] != crc & 0xffffffff:
                raise EvidenceError("PNG chunk CRC mismatch")
            if kind == b"IHDR":
                w, h, depth, color, comp, filt, interlace = struct.unpack(">IIBBBBB", body)
                depths = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8},
                          4: {8, 16}, 6: {8, 16}}
                if not w or not h or w > 0x7fffffff or h > 0x7fffffff or depth not in depths.get(color, set()) or comp or filt or interlace not in (0, 1):
                    raise EvidenceError("invalid PNG IHDR fields")
                dimensions = (w, h)
            elif kind == b"PLTE":
                if seen_data or seen_palette or not length or length % 3 or length > 768:
                    raise EvidenceError("invalid PNG palette")
                seen_palette = True
            elif kind == b"IDAT":
                if ended_data or (color == 3 and not seen_palette):
                    raise EvidenceError("invalid PNG image-data order")
                seen_data = True
            elif kind == b"IEND":
                if length or not seen_data or f.read(1):
                    raise EvidenceError("invalid PNG end or trailing bytes")
                return dimensions
            elif not kind[0] & 32:
                raise EvidenceError("unknown critical PNG chunk")
            if seen_data and kind != b"IDAT":
                ended_data = True


def verify(manifest, root, max_pixels=DEFAULT_MAX_PIXELS):
    errors, warnings, checked = [], [], 0
    result = {"valid": False, "errors": errors, "checkedFrames": 0,
              "warnings": warnings, "verificationScope": SCOPE}
    if not positive_int(max_pixels):
        errors.append("max_pixels must be a positive integer")
        return result
    if not isinstance(manifest, dict):
        errors.append("manifest must be an object")
        return result
    if manifest.get("schema") != SCHEMA:
        errors.append("unsupported schema")
    if not isinstance(manifest.get("contentKind"), str) or manifest["contentKind"] not in CONTENT_KINDS:
        errors.append("invalid contentKind")
    renderer = manifest.get("renderer")
    if not isinstance(renderer, str) or renderer not in RENDERERS:
        errors.append("invalid renderer")
    version = manifest.get("rendererVersion")
    if not isinstance(version, str) or not version.strip() or version.strip().lower() in {"latest", "unknown", "main", "master"} or version.startswith(("^", "~", ">", "<", "*")):
        errors.append("rendererVersion must identify an exact version or build")
    revision = manifest.get("sourceRevision")
    if not (type(revision) is int or isinstance(revision, str) and revision.strip()):
        errors.append("sourceRevision must be an integer or nonempty string")
    sha = manifest.get("sourceGitSha")
    if "sourceGitSha" not in manifest:
        errors.append("sourceGitSha is required (use null with provenanceLimitations if unavailable)")
    elif sha is None:
        limits = manifest.get("provenanceLimitations")
        if not isinstance(limits, list) or not limits or not all(isinstance(x, str) and x.strip() for x in limits):
            errors.append("null sourceGitSha requires a nonempty provenanceLimitations text list")
        else:
            warnings.append("Source Git SHA unavailable; repository provenance is unverified.")
    elif not isinstance(sha, str) or not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", sha):
        errors.append("sourceGitSha must be a full SHA or null")
    for field in ("width", "height", "frameCount"):
        if not positive_int(manifest.get(field)):
            errors.append(field + " must be a positive integer")
    if type(manifest.get("seed")) is not int:
        errors.append("seed must be an integer")
    fps = manifest.get("fps")
    if type(fps) not in (int, float) or fps <= 0 or (type(fps) is float and not math.isfinite(fps)):
        errors.append("fps must be a positive finite number")
    if "fpsNumerator" in manifest or "fpsDenominator" in manifest:
        num, den = manifest.get("fpsNumerator"), manifest.get("fpsDenominator")
        if not positive_int(num) or not positive_int(den):
            errors.append("fpsNumerator and fpsDenominator must both be positive integers")
        else:
            try:
                if not math.isclose(fps, num / den, rel_tol=1e-6, abs_tol=1e-8):
                    errors.append("fps does not match fpsNumerator / fpsDenominator")
            except (TypeError, OverflowError):
                errors.append("fractional FPS cannot be represented as a finite rate")
    if renderer in ("webgpu-path", "blender-cycles") and not positive_int(manifest.get("samples")):
        errors.append("path/Cycles rendering requires positive integer samples")
    if "assets" in manifest and not isinstance(manifest["assets"], list):
        errors.append("assets must be a list")
    if has_credentials(manifest):
        errors.append("manifest contains credentials in a URL")
    frames = manifest.get("frames")
    if not isinstance(frames, list) or not frames:
        errors.append("frames must be a nonempty list")
        return result
    if len(frames) != manifest.get("frameCount"):
        errors.append("frameCount does not match frames length")
    try:
        from PIL import Image
        image_errors = (Image.DecompressionBombError, Image.DecompressionBombWarning)
    except ImportError:
        Image = None
        image_errors = ()
        warnings.append("Pillow unavailable: PNG chunks/CRCs checked; pixel decoding not performed.")
    root = Path(root).resolve()
    seen_paths = set()
    for index, frame in enumerate(frames):
        try:
            if not isinstance(frame, dict):
                raise EvidenceError("frame must be an object")
            if type(frame.get("index")) is not int or frame["index"] != index:
                raise EvidenceError("indices must be contiguous and ordered from zero")
            for key in ("sha256", "snapshotHash"):
                if not isinstance(frame.get(key), str) or not HASH.fullmatch(frame[key]):
                    raise EvidenceError(key + " must be sha256: followed by 64 hex digits")
            path = local_image(root, frame.get("image"))
            if path in seen_paths:
                raise EvidenceError("frame image path duplicates an earlier frame")
            seen_paths.add(path)
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(block)
            if "sha256:" + digest.hexdigest() != frame["sha256"].lower():
                raise EvidenceError("frame SHA256 mismatch")
            width, height = png_dimensions(path)
            if width * height > max_pixels:
                raise EvidenceError("PNG exceeds the configured decoded-pixel limit")
            if (width, height) != (manifest.get("width"), manifest.get("height")):
                raise EvidenceError("PNG dimensions differ from manifest")
            if Image is not None:
                with warning_control.catch_warnings():
                    warning_control.simplefilter("error", Image.DecompressionBombWarning)
                    with Image.open(path) as image:
                        image.verify()
                    with Image.open(path) as image:
                        image.load()
            checked += 1
        except EvidenceError as exc:
            errors.append(f"frame {index}: {exc}")
        except image_errors:
            errors.append(f"frame {index}: Pillow refused image size under its safety policy")
        except (OSError, ValueError, SyntaxError, RuntimeError):
            errors.append(f"frame {index}: cannot read or decode frame")
    result.update(valid=not errors, checkedFrames=checked)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--max-pixels", type=int, default=DEFAULT_MAX_PIXELS,
                        help="positive decoded-pixel ceiling per frame (default: 100000000)")
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
        result = verify(data, args.root or args.manifest.parent, args.max_pixels)
    except (OSError, ValueError):
        result = {"valid": False, "errors": ["cannot read manifest or invalid JSON"], "checkedFrames": 0,
                  "warnings": [], "verificationScope": SCOPE}
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
