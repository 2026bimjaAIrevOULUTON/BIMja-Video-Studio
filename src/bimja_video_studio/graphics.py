"""Motion-graphics layers drawn with Pillow and animated by FFmpeg overlay expressions.

Each function returns one or more `Layer`s: a transparent PNG cropped to its content,
where it sits on the canvas, when it is on screen and how it animates in and out.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from .presets import Canvas
from .style import Theme, font, hex_rgb


@dataclass
class Layer:
    path: Path
    x: int
    y: int
    start: float
    end: float
    anim_in: str = "fade"      # fade | fade_up | slide_left | slide_right | none
    anim_out: str = "fade"     # fade | none
    t_in: float = 0.45
    t_out: float = 0.35
    distance: int = 0          # travel in pixels for fade_up / slide

    def clamp(self, duration: float) -> "Layer":
        self.start = max(0.0, min(self.start, duration))
        self.end = max(self.start, min(self.end, duration))
        span = self.end - self.start
        if self.t_in + self.t_out > span:
            k = span / max(self.t_in + self.t_out, 1e-6)
            self.t_in, self.t_out = self.t_in * k * 0.9, self.t_out * k * 0.9
        return self


@dataclass
class Painter:
    canvas: Canvas
    theme: Theme
    workdir: Path
    counter: list[int] = field(default_factory=lambda: [0])

    # ---------- helpers ----------
    def u(self, n: float) -> int:
        return max(1, int(round(self.canvas.unit * n)))

    def rgba(self, colour: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
        r, g, b = hex_rgb(colour)
        return r, g, b, int(round(255 * alpha))

    def blank(self, w: int | None = None, h: int | None = None) -> Image.Image:
        return Image.new("RGBA", (w or self.canvas.width, h or self.canvas.height), (0, 0, 0, 0))

    def save(self, im: Image.Image, tag: str, crop: bool = True, pad: int = 4) -> tuple[Path, int, int]:
        x = y = 0
        if crop:
            box = im.getbbox()
            if box:
                l, t, r, b = box
                l, t = max(0, l - pad), max(0, t - pad)
                r, b = min(im.width, r + pad), min(im.height, b + pad)
                im = im.crop((l, t, r, b))
                x, y = l, t
        self.counter[0] += 1
        path = self.workdir / f"layer-{self.counter[0]:03d}-{tag}.png"
        im.save(path)
        return path, x, y

    def wrap(self, text: str, kind: str, size: int, max_width: int) -> list[str]:
        f = font(kind, size)
        out: list[str] = []
        for para in str(text).split("\n"):
            words, line = para.split(), ""
            for w in words:
                trial = (line + " " + w).strip()
                if f.getlength(trial) <= max_width or not line:
                    line = trial
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    def text(self, draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str, kind: str, size: int,
             fill, anchor: str = "la", tracking: float = 0.0) -> float:
        f = font(kind, size)
        if not tracking:
            draw.text(xy, text, font=f, fill=fill, anchor=anchor)
            return f.getlength(text)
        x, y = xy
        for ch in text:
            draw.text((x, y), ch, font=f, fill=fill, anchor=anchor)
            x += f.getlength(ch) + tracking
        return x - xy[0]

    # ---------- backgrounds ----------
    def card_base(self, style: str = "grid", image: Path | None = None) -> Path:
        cv, th = self.canvas, self.theme
        if style == "image" and image and Path(image).exists():
            with Image.open(image) as src:
                src = src.convert("RGB")
                s = max(cv.width / src.width, cv.height / src.height)
                src = src.resize((math.ceil(src.width * s), math.ceil(src.height * s)), Image.LANCZOS)
                l, t = (src.width - cv.width) // 2, (src.height - cv.height) // 2
                im = src.crop((l, t, l + cv.width, t + cv.height)).filter(ImageFilter.GaussianBlur(self.u(1.6)))
            shade = Image.new("RGBA", im.size, self.rgba(th.ground, 0.62))
            im = Image.alpha_composite(im.convert("RGBA"), shade)
        else:
            im = Image.new("RGBA", (cv.width, cv.height), self.rgba(th.ground))
            if style == "grid":
                d = ImageDraw.Draw(im)
                step = self.u(6)
                col = self.rgba(th.line, 0.55)
                # Faint isometric grid (30 degree lines), as on the BIMja end cards.
                tan30 = math.tan(math.radians(30))
                span = cv.width + cv.height
                for k in range(-span, span, step):
                    d.line([(k, 0), (k + cv.height / tan30, cv.height)], fill=col, width=1)
                    d.line([(k, cv.height), (k + cv.height / tan30, 0)], fill=col, width=1)
                vignette = Image.new("L", (cv.width, cv.height), 0)
                vd = ImageDraw.Draw(vignette)
                vd.ellipse((-cv.width * 0.25, -cv.height * 0.25, cv.width * 1.25, cv.height * 1.25), fill=255)
                vignette = vignette.filter(ImageFilter.GaussianBlur(self.u(18)))
                ground = Image.new("RGBA", im.size, self.rgba(th.ground))
                im = Image.composite(im, ground, vignette)
        self.counter[0] += 1
        path = self.workdir / f"base-{self.counter[0]:03d}.png"
        im.convert("RGB").save(path)
        return path

    # ---------- title-type cards ----------
    def title_stack(self, start: float, end: float, title: str, subtitle: str = "", kicker: str = "",
                    align: str = "left", scale: float = 1.0) -> list[Layer]:
        cv, th = self.canvas, self.theme
        l, t, r, b = cv.safe_box()
        width = r - l
        title_size = int(self.u(7.2 if cv.width >= cv.height else 8.4) * scale)
        sub_size = int(self.u(3.0 if cv.width >= cv.height else 3.8) * scale)
        kick_size = int(self.u(1.9 if cv.width >= cv.height else 2.6) * scale)
        title_lines = self.wrap(title, "display", title_size, int(width * 0.86))
        sub_lines = self.wrap(subtitle, "regular", sub_size, int(width * 0.8)) if subtitle else []
        lh_title, lh_sub = int(title_size * 1.08), int(sub_size * 1.35)
        block_h = (kick_size * 2.4 if kicker else 0) + lh_title * len(title_lines) + (
            self.u(2) + lh_sub * len(sub_lines) if sub_lines else 0)
        top = int(cv.height / 2 - block_h / 2)
        x0 = l if align == "left" else cv.width // 2
        anchor_x = "l" if align == "left" else "m"
        layers: list[Layer] = []
        y = top
        if kicker:
            rule = self.blank()
            d = ImageDraw.Draw(rule)
            rw = self.u(7)
            rx = x0 if align == "left" else x0 - rw // 2
            d.rectangle((rx, y, rx + rw, y + max(2, self.u(0.45))), fill=self.rgba(th.accent))
            p, px, py = self.save(rule, "rule")
            layers.append(Layer(p, px, py, start, end, "slide_left", "fade", 0.5, 0.35, self.u(4)))
            k = self.blank()
            d = ImageDraw.Draw(k)
            self.text(d, (x0, y + self.u(1.4)), kicker.upper(), "mono", kick_size, self.rgba(th.accent),
                      anchor=anchor_x + "t", tracking=kick_size * 0.12 if align == "left" else 0)
            p, px, py = self.save(k, "kicker")
            layers.append(Layer(p, px, py, start + 0.12, end, "fade_up", "fade", 0.5, 0.35, self.u(1.5)))
            y += int(kick_size * 2.4)
        tt = self.blank()
        d = ImageDraw.Draw(tt)
        for i, line in enumerate(title_lines):
            self.text(d, (x0, y + i * lh_title), line, "display", title_size, self.rgba(th.ink), anchor=anchor_x + "t")
        p, px, py = self.save(tt, "title")
        layers.append(Layer(p, px, py, start + 0.25, end, "fade_up", "fade", 0.6, 0.35, self.u(2.2)))
        y += lh_title * len(title_lines)
        if sub_lines:
            y += self.u(2)
            st = self.blank()
            d = ImageDraw.Draw(st)
            for i, line in enumerate(sub_lines):
                self.text(d, (x0, y + i * lh_sub), line, "regular", sub_size, self.rgba(th.muted), anchor=anchor_x + "t")
            p, px, py = self.save(st, "subtitle")
            layers.append(Layer(p, px, py, start + 0.45, end, "fade_up", "fade", 0.6, 0.35, self.u(1.5)))
        return layers

    def end_lines(self, start: float, end: float, title: str, lines: list[str], logo: Path | None = None) -> list[Layer]:
        layers = self.title_stack(start, end, title, "\n".join(lines), "", align="center", scale=0.85)
        if logo and Path(logo).exists():
            with Image.open(logo) as lg:
                lg = lg.convert("RGBA")
                target_h = self.u(9)
                lg = lg.resize((max(1, int(lg.width * target_h / lg.height)), target_h), Image.LANCZOS)
            im = self.blank()
            _, t, _, b = self.canvas.safe_box()
            im.alpha_composite(lg, ((self.canvas.width - lg.width) // 2, b - lg.height))
            p, px, py = self.save(im, "logo")
            layers.append(Layer(p, px, py, start + 0.6, end, "fade", "fade", 0.6, 0.35))
        return layers

    # ---------- overlays on footage ----------
    def lower_third(self, start: float, end: float, title: str, subtitle: str = "", position: str = "left") -> list[Layer]:
        cv, th = self.canvas, self.theme
        l, t, r, b = cv.safe_box()
        ts, ss = self.u(3.3 if cv.width >= cv.height else 4.2), self.u(2.2 if cv.width >= cv.height else 3.0)
        ft, fs = font("semibold", ts), font("regular", ss)
        maxw = int((r - l) * (0.55 if cv.width >= cv.height else 0.9))
        title_lines = self.wrap(title, "semibold", ts, maxw)
        sub_lines = self.wrap(subtitle, "regular", ss, maxw) if subtitle else []
        tw = max([ft.getlength(x) for x in title_lines] + [fs.getlength(x) for x in sub_lines] + [1])
        pad, bar = self.u(1.8), max(3, self.u(0.6))
        h = int(pad * 2 + ts * 1.2 * len(title_lines) + (self.u(0.8) + ss * 1.35 * len(sub_lines) if sub_lines else 0))
        w = int(tw + pad * 2 + bar + self.u(0.6))
        x = l if position == "left" else r - w
        # Sit above the caption band (two caption lines plus padding) so the two never overlap.
        cap = self.u(3.05 if cv.width >= cv.height else 4.2)
        y = b - h - int(cap * 1.35 * 2 + cap * 0.56 * 2 + self.u(2))
        im = self.blank()
        d = ImageDraw.Draw(im)
        d.rectangle((x, y, x + w, y + h), fill=self.rgba(th.surface, 0.86))
        d.rectangle((x, y, x + bar, y + h), fill=self.rgba(th.accent))
        ty = y + pad
        for line in title_lines:
            d.text((x + bar + pad, ty), line, font=ft, fill=self.rgba(th.ink))
            ty += int(ts * 1.2)
        if sub_lines:
            ty += self.u(0.8)
            for line in sub_lines:
                d.text((x + bar + pad, ty), line, font=fs, fill=self.rgba(th.muted))
                ty += int(ss * 1.35)
        p, px, py = self.save(im, "lower-third")
        direction = "slide_left" if position == "left" else "slide_right"
        return [Layer(p, px, py, start, end, direction, "fade", 0.55, 0.4, self.u(6))]

    def label_box(self, text: str, size: int | None = None) -> Image.Image:
        th = self.theme
        size = size or self.u(2.4 if self.canvas.width >= self.canvas.height else 3.1)
        f = font("semibold", size)
        lines = self.wrap(text, "semibold", size, int(self.canvas.width * 0.32))
        tw = max(f.getlength(x) for x in lines)
        pad = self.u(1.1)
        w, h = int(tw + pad * 2), int(size * 1.25 * len(lines) + pad * 1.6)
        im = self.blank(w + 4, h + 4)
        d = ImageDraw.Draw(im)
        d.rectangle((2, 2, w + 2, h + 2), fill=self.rgba(th.surface, 0.9), outline=self.rgba(th.accent), width=max(2, self.u(0.25)))
        for i, line in enumerate(lines):
            d.text((2 + pad, 2 + pad * 0.8 + i * size * 1.25), line, font=f, fill=self.rgba(th.ink))
        return im

    def callout(self, start: float, end: float, target: tuple[float, float], label: str, side: str = "auto") -> list[Layer]:
        """Marker on a canvas point with a leader line to a label."""
        cv, th = self.canvas, self.theme
        tx, ty = target
        l, t, r, b = cv.safe_box()
        box = self.label_box(label)
        if side == "auto":
            side = "left" if tx > cv.width * 0.55 else "right"
        reach = self.u(14)
        elbow_y = ty - self.u(8) if ty > cv.height * 0.35 else ty + self.u(8)
        ex = tx + (reach if side == "right" else -reach)
        bx = ex if side == "right" else ex - box.width
        by = elbow_y - box.height / 2
        bx = min(max(bx, l), r - box.width)
        by = min(max(by, t), b - box.height)
        ex = bx if side == "right" else bx + box.width
        elbow_y = by + box.height / 2
        marker = self.blank()
        d = ImageDraw.Draw(marker)
        ring, dot, lw = self.u(1.6), self.u(0.55), max(2, self.u(0.28))
        d.ellipse((tx - ring, ty - ring, tx + ring, ty + ring), outline=self.rgba(th.accent), width=lw)
        d.ellipse((tx - dot, ty - dot, tx + dot, ty + dot), fill=self.rgba(th.accent))
        # Leader: from the ring edge to an elbow, then horizontal into the label.
        ang = math.atan2(elbow_y - ty, ((tx + ex) / 2) - tx)
        sx, sy = tx + ring * math.cos(ang), ty + ring * math.sin(ang)
        mid_x = tx + (ex - tx) * 0.45
        d.line([(sx, sy), (mid_x, elbow_y), (ex, elbow_y)], fill=self.rgba(th.ink, 0.95), width=lw, joint="curve")
        p1, x1, y1 = self.save(marker, "callout-marker")
        im = self.blank()
        im.alpha_composite(box, (int(bx), int(by)))
        p2, x2, y2 = self.save(im, "callout-label")
        return [Layer(p1, x1, y1, start, end, "fade", "fade", 0.35, 0.3),
                Layer(p2, x2, y2, start + 0.25, end, "fade_up", "fade", 0.45, 0.3, self.u(1.2))]

    def highlight(self, start: float, end: float, box: tuple[float, float, float, float], shape: str = "rect",
                  dim: float = 0.45, label: str = "") -> list[Layer]:
        """Dim everything outside a region and outline it."""
        cv, th = self.canvas, self.theme
        x0, y0, x1, y1 = box
        layers: list[Layer] = []
        if dim > 0:
            shade = Image.new("RGBA", (cv.width, cv.height), self.rgba(th.ground, dim))
            hole = Image.new("L", (cv.width, cv.height), 255)
            hd = ImageDraw.Draw(hole)
            (hd.ellipse if shape == "ellipse" else hd.rectangle)((x0, y0, x1, y1), fill=0)
            hole = hole.filter(ImageFilter.GaussianBlur(self.u(0.6)))
            shade.putalpha(Image.eval(hole, lambda v: int(v * dim)))
            p, px, py = self.save(shade, "highlight-dim", crop=False)
            layers.append(Layer(p, 0, 0, start, end, "fade", "fade", 0.5, 0.4))
        ol = self.blank()
        d = ImageDraw.Draw(ol)
        lw = max(2, self.u(0.35))
        (d.ellipse if shape == "ellipse" else d.rectangle)((x0, y0, x1, y1), outline=self.rgba(th.accent), width=lw)
        if shape != "ellipse":
            c = self.u(2.2)  # corner ticks, a drafting touch
            for (cx, cy, sx, sy) in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
                d.line([(cx - sx * lw, cy + sy * c), (cx - sx * lw, cy - sy * lw), (cx + sx * c, cy - sy * lw)],
                       fill=self.rgba(th.ink), width=lw)
        p, px, py = self.save(ol, "highlight-outline")
        layers.append(Layer(p, px, py, start + 0.15, end, "fade", "fade", 0.4, 0.35))
        if label:
            lb = self.label_box(label)
            im = self.blank()
            lx = int(min(max(x0, 0), cv.width - lb.width))
            ly = int(y0 - lb.height - self.u(1)) if y0 - lb.height - self.u(1) > cv.safe_box()[1] else int(y1 + self.u(1))
            im.alpha_composite(lb, (lx, min(ly, cv.height - lb.height)))
            p, px, py = self.save(im, "highlight-label")
            layers.append(Layer(p, px, py, start + 0.35, end, "fade_up", "fade", 0.45, 0.3, self.u(1.2)))
        return layers

    def dimension(self, start: float, end: float, a: tuple[float, float], b: tuple[float, float], text: str) -> list[Layer]:
        """Architectural dimension line between two canvas points, with ticks and a value."""
        th = self.theme
        im = self.blank()
        d = ImageDraw.Draw(im)
        lw = max(2, self.u(0.25))
        (ax, ay), (bx, by) = a, b
        d.line([a, b], fill=self.rgba(th.ink), width=lw)
        ang = math.atan2(by - ay, bx - ax)
        tick = self.u(1.3)
        for (px, py) in (a, b):
            dx, dy = math.cos(ang + math.pi / 4) * tick, math.sin(ang + math.pi / 4) * tick
            d.line([(px - dx, py - dy), (px + dx, py + dy)], fill=self.rgba(th.accent), width=lw + 1)
        size = self.u(2.2)
        f = font("mono", size)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        tw = f.getlength(text)
        pad = self.u(0.6)
        nx, ny = -math.sin(ang), math.cos(ang)
        cx, cy = mx - nx * self.u(2.2), my - ny * self.u(2.2)
        d.rectangle((cx - tw / 2 - pad, cy - size / 2 - pad, cx + tw / 2 + pad, cy + size / 2 + pad),
                    fill=self.rgba(th.surface, 0.85))
        d.text((cx, cy), text, font=f, fill=self.rgba(th.ink), anchor="mm")
        p, px, py = self.save(im, "dimension")
        return [Layer(p, px, py, start, end, "fade", "fade", 0.45, 0.35)]

    def north(self, start: float, end: float, rotation_deg: float = 0.0, corner: str = "top-right") -> list[Layer]:
        th = self.theme
        size = self.u(5)
        im = self.blank(size * 2, size * 2 + self.u(3))
        d = ImageDraw.Draw(im)
        c = size
        pts = [(0, -size * 0.85), (size * 0.42, size * 0.6), (0, size * 0.3), (-size * 0.42, size * 0.6)]
        rot = math.radians(rotation_deg)
        tp = [(c + x * math.cos(rot) - y * math.sin(rot), c + x * math.sin(rot) + y * math.cos(rot)) for x, y in pts]
        d.polygon(tp, fill=self.rgba(th.ink), outline=self.rgba(th.ground))
        d.polygon([tp[0], tp[1], tp[2]], fill=self.rgba(th.accent))
        d.text((c, size * 2 + self.u(1)), "N", font=font("semibold", self.u(2.2)), fill=self.rgba(th.ink), anchor="mm")
        canvas = self.blank()
        l, t, r, b = self.canvas.safe_box()
        x = r - im.width if "right" in corner else l
        y = t if "top" in corner else b - im.height
        canvas.alpha_composite(im, (x, y))
        p, px, py = self.save(canvas, "north")
        return [Layer(p, px, py, start, end, "fade", "fade", 0.5, 0.35)]

    def text_note(self, start: float, end: float, text: str, at: tuple[float, float], kind: str = "semibold",
                  size: float = 2.6, plate: bool = True) -> list[Layer]:
        th = self.theme
        px_size = self.u(size)
        if plate:
            box = self.label_box(text, px_size)
        else:
            lines = self.wrap(text, kind, px_size, int(self.canvas.width * 0.5))
            f = font(kind, px_size)
            box = self.blank(int(max(f.getlength(x) for x in lines)) + 8, int(px_size * 1.3 * len(lines)) + 8)
            d = ImageDraw.Draw(box)
            for i, line in enumerate(lines):
                d.text((4, 4 + i * px_size * 1.3), line, font=f, fill=self.rgba(th.ink), stroke_width=max(1, px_size // 14),
                       stroke_fill=self.rgba(th.ground, 0.8))
        im = self.blank()
        x = int(min(max(at[0], 0), self.canvas.width - box.width))
        y = int(min(max(at[1], 0), self.canvas.height - box.height))
        im.alpha_composite(box, (x, y))
        p, px_, py_ = self.save(im, "note")
        return [Layer(p, px_, py_, start, end, "fade_up", "fade", 0.45, 0.35, self.u(1.2))]

    def image(self, start: float, end: float, path: Path, corner: str = "bottom-right", height: float = 6.0,
              opacity: float = 0.9) -> list[Layer]:
        with Image.open(path) as lg:
            lg = lg.convert("RGBA")
            target_h = self.u(height)
            lg = lg.resize((max(1, int(lg.width * target_h / lg.height)), target_h), Image.LANCZOS)
        if opacity < 1:
            a = lg.getchannel("A").point(lambda v: int(v * opacity))
            lg.putalpha(a)
        l, t, r, b = self.canvas.safe_box()
        x = r - lg.width if "right" in corner else l
        y = t if "top" in corner else b - lg.height
        p = self.workdir / f"image-{self.counter[0]:03d}.png"
        self.counter[0] += 1
        lg.save(p)
        return [Layer(p, x, y, start, end, "fade", "fade", 0.5, 0.4)]
