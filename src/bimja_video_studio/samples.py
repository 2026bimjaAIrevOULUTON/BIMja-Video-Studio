"""Synthetic test footage: an orbit around an abstract massing study.

Everything here is generated from code, so the samples carry no client model, render,
name or figure. Use them to test recipes, presets and CI without real project data.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# Abstract blocks: (cx, cy, z0, sx, sy, height, tint). Units are arbitrary metres.
MASSING = [
    (0, 0, 0, 30, 18, 6, (196, 199, 204)),        # podium
    (-6, -2, 6, 10, 10, 34, (172, 182, 196)),     # tower A
    (8, 3, 6, 9, 8, 22, (186, 190, 198)),         # tower B
    (8, -6, 6, 6, 4, 4, (210, 200, 188)),         # plant deck
    (-16, 7, 0, 8, 6, 9, (200, 196, 190)),        # annex
    (17, -8, 0, 4, 4, 12, (160, 168, 180)),       # stair core
]


def _boxes():
    for cx, cy, z0, sx, sy, hz, tint in MASSING:
        x0, x1, y0, y1, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, z0 + hz
        v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        faces = [((0, 1, 5, 4), (0, -1, 0)), ((1, 2, 6, 5), (1, 0, 0)), ((2, 3, 7, 6), (0, 1, 0)),
                 ((3, 0, 4, 7), (-1, 0, 0)), ((4, 5, 6, 7), (0, 0, 1))]
        yield v, faces, tint


def _camera(angle: float, dist: float, height: float, target=(0.0, 0.0, 10.0)):
    eye = np.array([math.cos(angle) * dist, math.sin(angle) * dist, height])
    tgt = np.array(target)
    f = tgt - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return eye, f, r, u


def render_frame(t: float, width: int, height: int, sun=(0.45, -0.6, 0.65)) -> Image.Image:
    """Render one frame of the orbit; t runs 0..1 over the shot."""
    angle = math.radians(-35 + 70 * (0.5 - 0.5 * math.cos(math.pi * t)))
    eye, f, r, u = _camera(angle, 95 - 10 * t, 38 - 6 * t)
    focal = 1.55 * width / 2

    def proj(p):
        d = np.array(p) - eye
        z = d @ f
        return (width / 2 + focal * (d @ r) / z, height / 2 - focal * (d @ u) / z, z)

    # Sky above the horizon, ground below it (the camera has no roll, so the horizon is level).
    hdir = np.array([f[0], f[1], 0.0])
    hdir /= np.linalg.norm(hdir)
    horizon = height / 2 - focal * float(hdir @ u) / float(hdir @ f)
    rows = np.arange(height)[:, None].astype(float)
    sky_t = np.clip(rows / max(1.0, horizon), 0, 1)
    gnd_t = np.clip((rows - horizon) / max(1.0, height - horizon), 0, 1)
    sky = np.array([28, 34, 44]) * (1 - sky_t) + np.array([104, 112, 124]) * sky_t
    gnd = np.array([70, 74, 80]) * (1 - gnd_t) + np.array([52, 55, 60]) * gnd_t
    img = np.where(rows < horizon, sky, gnd)[:, None, :].repeat(width, axis=1)
    im = Image.fromarray(img.astype(np.uint8), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    for k in range(-60, 61, 10):
        for a, b in (((k, -60, 0), (k, 60, 0)), ((-60, k, 0), (60, k, 0))):
            pa, pb = proj(a), proj(b)
            if pa[2] > 1 and pb[2] > 1:
                d.line([(pa[0], pa[1]), (pb[0], pb[1])], fill=(96, 102, 110, 120), width=1)
    # Soft contact shadows.
    shadow = Image.new("L", (width, height), 0)
    sd = ImageDraw.Draw(shadow)
    sx, sy, sz = sun
    for v, _, _ in _boxes():
        top_pts = v[4:]
        h = v[4][2]
        cast = [(x - sx / sz * h, y - sy / sz * h, 0) for x, y, _ in top_pts]
        pts = [proj(p)[:2] for p in list(v[:4]) + cast]
        hull = _hull(pts)
        sd.polygon(hull, fill=110)
    shadow = shadow.filter(ImageFilter.GaussianBlur(width / 300))
    im.paste((20, 22, 26), (0, 0), shadow)
    d = ImageDraw.Draw(im, "RGBA")
    # Faces, far to near.
    polys = []
    light = np.array(sun) / np.linalg.norm(sun)
    for v, faces, tint in _boxes():
        for idx, n in faces:
            centre = np.mean([v[i] for i in idx], axis=0)
            if np.dot(np.array(n), eye - centre) <= 0:
                continue
            pts = [proj(v[i]) for i in idx]
            shade = 0.55 + 0.45 * max(0.0, float(np.dot(n, light)))
            col = tuple(int(c * shade) for c in tint)
            polys.append((np.mean([p[2] for p in pts]), [(p[0], p[1]) for p in pts], col, n))
    for _, pts, col, n in sorted(polys, key=lambda q: -q[0]):
        d.polygon(pts, fill=col, outline=(40, 44, 50, 160))
        if n[2] == 0:  # glazing bands on walls
            for k in range(1, 8):
                a = [pts[0][0] + (pts[3][0] - pts[0][0]) * k / 8, pts[0][1] + (pts[3][1] - pts[0][1]) * k / 8]
                b = [pts[1][0] + (pts[2][0] - pts[1][0]) * k / 8, pts[1][1] + (pts[2][1] - pts[1][1]) * k / 8]
                d.line([tuple(a), tuple(b)], fill=(60, 70, 86, 70), width=max(1, width // 960))
    return im


def _hull(points):
    pts = sorted(set((round(x, 2), round(y, 2)) for x, y in points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def make_sequence(folder: Path | str, frames: int = 96, width: int = 1920, height: int = 1080,
                  prefix: str = "frame_", start: int = 0, skip: list[int] | None = None) -> dict:
    """Write a numbered PNG sequence the way Navisworks exports animations.

    `skip` drops frame numbers to test gap handling.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    skip = set(skip or [])
    written = 0
    for i in range(frames):
        n = start + i
        if n in skip:
            continue
        render_frame(i / max(1, frames - 1), width, height).save(folder / f"{prefix}{n:05d}.png", optimize=False,
                                                                  compress_level=1)
        written += 1
    return {"folder": str(folder), "frames": written, "width": width, "height": height,
            "pattern": f"{prefix}%05d.png", "skipped": sorted(skip)}


def make_still(path: Path | str, width: int = 1920, height: int = 1080, t: float = 0.5) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    render_frame(t, width, height).save(path)
    return path
