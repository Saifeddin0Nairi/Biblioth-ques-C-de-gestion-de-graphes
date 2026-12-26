"""draw.py - small vector drawing layer used by figures.py.

A Fig collects SVG elements. Text is measured with HarfBuzz, so labels can be
placed exactly, and is written in one of two ways:
  outline=True   glyph outlines: the SVG looks the same everywhere (README)
  outline=False  real text: selectable and searchable once in the PDF report
"""
import math
import os

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
FACES = {
    "sans":   ("AtkinsonHyperlegibleNext-Regular", "Atkinson Hyperlegible Next", 400, "normal"),
    "sansb":  ("AtkinsonHyperlegibleNext-Bold", "Atkinson Hyperlegible Next", 700, "normal"),
    "sansi":  ("AtkinsonHyperlegibleNext-Italic", "Atkinson Hyperlegible Next", 400, "italic"),
    "mono":   ("AtkinsonHyperlegibleMono-Regular", "Atkinson Hyperlegible Mono", 400, "normal"),
    "monob":  ("AtkinsonHyperlegibleMono-Bold", "Atkinson Hyperlegible Mono", 700, "normal"),
    "serif":  ("CrimsonPro-Regular", "Crimson Pro", 400, "normal"),
    "serifb": ("CrimsonPro-Bold", "Crimson Pro", 700, "normal"),
}

# Colour carries meaning: blue = matrix, orange = list, green = what an algorithm
# computes. Within a hue, the light tone is unweighted and the dark one weighted.
LIGHT = dict(bg="#FFFFFF", ink="#17212B", ink2="#55616D", rule="#D3DAE0", faint="#AEB9C3",
             edge="#C3CCD4", mat1="#4A94E6", mat2="#134A95", matw="#E8F1FC", matw2="#D6E6F9",
             lst1="#F0762F", lst2="#A63C06", lstw="#FDEDE2", lstw2="#FADAC6",
             alg="#008A73", alg2="#045C4C", algw="#DDF3EE", mat="#2374D8", lst="#EE6F2A",
             on1="#17212B", on2="#FFFFFF", ona="#FFFFFF", ramp0="#E9F7F3", ramp1="#3DB29B", idle="#EDF0F3")
DARK = dict(bg="#0D1117", ink="#E6EDF3", ink2="#A3ADB8", rule="#30363D", faint="#56616C",
            edge="#3D4650", mat1="#7DBBFF", mat2="#3A83E4", matw="#0F2038", matw2="#14305A",
            lst1="#FFAC7C", lst2="#E0672A", lstw="#2C1A10", lstw2="#472616",
            alg="#2AC0A4", alg2="#7FE3D0", algw="#0C2B27", mat="#4C97F0", lst="#E86F2A",
            on1="#0D1117", on2="#0D1117", ona="#0D1117", ramp0="#0F2B28", ramp1="#1C8A76", idle="#1A2028")

_cache = {}


def _face(key):
    if key not in _cache:
        path = os.path.join(FONTS, FACES[key][0] + ".ttf")
        tt = TTFont(path)
        face = hb.Face(hb.Blob.from_file_path(path))
        _cache[key] = (tt, tt.getGlyphSet(), hb.Font(face), tt["head"].unitsPerEm)
    return _cache[key]


def shape(s, key):
    _, _, font, upem = _face(key)
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": True, "liga": False})
    return [(i.codepoint, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)], upem


def text_width(s, size, key="sans"):
    glyphs, upem = shape(s, key)
    return sum(a for _, a in glyphs) * size / upem


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") if v % 1 else str(int(v))


class Fig:
    def __init__(self, w, h, theme, outline=True, title="", desc="", pad=0):
        self.w, self.h, self.c, self.outline, self.pad = w, h, theme, outline, pad
        self.title, self.desc = title, desc
        self.body, self.glyphs, self.animated = [], {}, False

    def col(self, name):
        return self.c.get(name, name) if name else "none"

    def add(self, s):
        self.body.append(s)

    # ---- shapes ----
    def path(self, d, fill=None, stroke=None, sw=1.5, cap="round", join="round", dash=None, op=None, at=None):
        """at: time in seconds at which the shape appears; without animation it is always visible."""
        a = f'fill="{self.col(fill)}"'
        if stroke:
            a += f' stroke="{self.col(stroke)}" stroke-width="{n(sw)}" stroke-linecap="{cap}" stroke-linejoin="{join}"'
            if dash:
                a += f' stroke-dasharray="{dash}"'
        if op is not None:
            a += f' opacity="{op}"'
        if at is not None:
            self.animated = True
            a += f' class="t" style="animation-delay:{n(at)}s"'
        self.add(f'<path d="{d}" {a}/>')

    def line(self, x1, y1, x2, y2, stroke="ink", sw=1.5, cap="butt", dash=None, at=None):
        self.path(f"M{n(x1)} {n(y1)}L{n(x2)} {n(y2)}", None, stroke, sw, cap, "round", dash, at=at)

    def circle(self, x, y, r, fill=None, stroke=None, sw=1.5):
        a = f'fill="{self.col(fill)}"'
        if stroke:
            a += f' stroke="{self.col(stroke)}" stroke-width="{n(sw)}"'
        self.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" {a}/>')

    def pill(self, x, y, w, h, fill=None, stroke=None, sw=1.5, r=None):
        r = min(w, h) / 2 if r is None else r
        a = f'fill="{self.col(fill)}"'
        if stroke:
            a += f' stroke="{self.col(stroke)}" stroke-width="{n(sw)}"'
        self.add(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="{n(r)}" {a}/>')

    # ---- text ----
    def text(self, x, y, s, size=16, font="sans", fill="ink", anchor="start", rotate=0, halo=None):
        if not s:
            return 0
        w = text_width(s, size, font)
        dx = {"start": 0, "middle": -w / 2, "end": -w}[anchor]
        rot = f"rotate({n(rotate)} {n(x)} {n(y)})" if rotate else ""
        if not self.outline:
            _, fam, weight, style = FACES[font]
            a = f'font-family="{fam}" font-size="{n(size)}" fill="{self.col(fill)}"'
            if weight != 400:
                a += f' font-weight="{weight}"'
            if style != "normal":
                a += f' font-style="{style}"'
            if rot:
                a += f' transform="{rot}"'
            if halo:
                self.add(f'<text x="{n(x + dx)}" y="{n(y)}" {a} stroke="{self.col(halo)}" stroke-width="5" '
                         f'stroke-linejoin="round">{esc(s)}</text>')
            self.add(f'<text x="{n(x + dx)}" y="{n(y)}" {a}>{esc(s)}</text>')
            return w
        tt, gs, _, upem = _face(font)
        glyphs, _ = shape(s, font)
        k, pen, uses = size / upem, 0, []
        order = tt.getGlyphOrder()
        for gid, adv in glyphs:
            name = f"{font}{gid}"
            if name not in self.glyphs:
                p = SVGPathPen(gs, ntos=lambda v: str(int(round(v))))
                gs[order[gid]].draw(p)
                self.glyphs[name] = p.getCommands()
            if self.glyphs[name]:
                uses.append(f'<use href="#{name}"' + (f' x="{int(pen)}"' if pen else "") + "/>")
            pen += adv
        tr = (rot + " " if rot else "") + f"translate({n(x + dx)} {n(y)}) scale({k:.5f} {-k:.5f})"
        if halo:
            self.add(f'<g fill="none" stroke="{self.col(halo)}" stroke-width="{n(5 / k)}" stroke-linejoin="round" '
                     f'transform="{tr}">{"".join(uses)}</g>')
        self.add(f'<g fill="{self.col(fill)}" transform="{tr}">{"".join(uses)}</g>')
        return w

    # ---- output ----
    # shapes appear one after the other, once; not at all for readers who ask for less motion
    MOTION = ("<style>.t{animation:t .4s ease-out both}@keyframes t{from{opacity:0}}"
              "@media (prefers-reduced-motion:reduce){.t{animation:none}}</style>")

    def svg(self):
        defs = "".join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items() if d)
        p, w, h = self.pad, self.w + 2 * self.pad, self.h + 2 * self.pad
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{n(-p)} {n(-p)} {n(w)} {n(h)}" '
                f'width="{n(w)}" height="{n(h)}" role="img">'
                f"<title>{esc(self.title)}</title><desc>{esc(self.desc)}</desc>"
                + (self.MOTION if self.animated else "")
                + (f"<defs>{defs}</defs>" if defs else "")
                + f'<rect x="{n(-p)}" y="{n(-p)}" width="{n(w)}" height="{n(h)}" rx="{n(p / 2)}" fill="{self.col("bg")}"/>'
                + "".join(self.body) + "</svg>\n")


# ---- geometry ----

def bezier(p0, p1, p2, p3, t):
    u = 1 - t
    return tuple(u**3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t**3 * d for a, b, c, d in zip(p0, p1, p2, p3))


def ribbon(curve, width, steps=48):
    """Closed path around curve(t), t in [0,1], with full width width(t)."""
    pts = [curve(i / steps) for i in range(steps + 1)]
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(i - 1, 0)], pts[min(i + 1, steps)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1
        h = width(i / steps) / 2
        left.append((x - dy / d * h, y + dx / d * h))
        right.append((x + dy / d * h, y - dx / d * h))
    pts = left + right[::-1]
    return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in pts) + "Z"


def taper(p, q, r, w0=6.0, w1=1.2, bend=0.0, gap=0.0):
    """Arc p -> q drawn wide at its source and narrow at its destination."""
    (x0, y0), (x1, y1) = p, q
    mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend

    def quad(t):
        u = 1 - t
        return u * u * x0 + 2 * u * t * mx + t * t * x1, u * u * y0 + 2 * u * t * my + t * t * y1

    length = math.hypot(x1 - x0, y1 - y0) or 1
    a, b = (r + gap) / length, 1 - (r + gap) / length
    return ribbon(lambda t: quad(a + (b - a) * t), lambda t: w0 + (w1 - w0) * t, 16 if bend else 2)
