"""Tiny pixel-art engine that renders crisp, animated SVGs GitHub can display.

Everything is drawn on integer grids ("layers"). A layer with unit=4 means one
art pixel is 4x4 screen pixels. Same-colour pixels are merged into rectangles
so the SVGs stay small. Animations are plain CSS inside the SVG, which GitHub
renders when the SVG is shown through an <img> tag.
"""
from __future__ import annotations

import html

# ───────────────────────── palette ─────────────────────────
C = dict(
    ink="#0b0c1c", night="#0f1230", navy="#161a3d", navy2="#1d2250", wall="#1c1e3d", wall2="#18193a",
    trim="#2a2d5a", floor="#2b2140", floor2="#241b36", floorline="#1d162c",
    wood="#6b4a35", woodL="#8a6246", woodD="#4a3224", woodDD="#33221a",
    metal="#3b3f5c", metalL="#5a5f88", metalD="#26283f", metalDD="#1a1b2e",
    screen="#070b18", white="#eceaff", gray="#8a8fb3", grayD="#5a5f80",
    cyan="#3ee6ff", cyanL="#a6f5ff", cyanD="#1a8fb3", purple="#9b5cff", purpleL="#c9a6ff", purpleD="#5b3a9c",
    orange="#ff9f43", orangeL="#ffc078", orangeD="#c46a1e", pink="#ff5fa2", pinkD="#b8306e",
    green="#5cff9b", greenM="#34c26f", greenD="#1f7a49", greenDD="#145234",
    yellow="#ffe066", red="#ff5f5f", redD="#b83a3a",
    skin="#e8b48a", skinD="#c48a66", hair="#1a1420", hairL="#3a2d4a",
    hoodie="#3b2f7a", hoodieL="#5a48b0", hoodieD="#2a2058",
)

# ───────────────────────── 3x5 pixel font ─────────────────────────
_F = {
    "A": "010 101 111 101 101", "B": "110 101 110 101 110", "C": "011 100 100 100 011",
    "D": "110 101 101 101 110", "E": "111 100 110 100 111", "F": "111 100 110 100 100",
    "G": "011 100 101 101 011", "H": "101 101 111 101 101", "I": "111 010 010 010 111",
    "J": "001 001 001 101 010", "K": "101 101 110 101 101", "L": "100 100 100 100 111",
    "M": "10001 11011 10101 10001 10001", "N": "1001 1101 1011 1001 1001",
    "O": "010 101 101 101 010", "P": "110 101 110 100 100", "Q": "010 101 101 110 011",
    "R": "110 101 110 101 101", "S": "011 100 010 001 110", "T": "111 010 010 010 010",
    "U": "101 101 101 101 111", "V": "101 101 101 101 010", "W": "10001 10001 10101 11011 10001",
    "X": "101 101 010 101 101", "Y": "101 101 010 010 010", "Z": "111 001 010 100 111",
    "0": "111 101 101 101 111", "1": "010 110 010 010 111", "2": "110 001 010 100 111",
    "3": "110 001 010 001 110", "4": "101 101 111 001 001", "5": "111 100 110 001 110",
    "6": "011 100 111 101 111", "7": "111 001 010 010 010", "8": "111 101 111 101 111",
    "9": "111 101 111 001 110", " ": "000 000 000 000 000", ".": "0 0 0 0 1", ",": "00 00 00 01 10",
    ":": "0 1 0 1 0", ";": "00 01 00 01 10", "-": "000 000 111 000 000", "_": "000 000 000 000 111",
    "/": "001 001 010 100 100", "\\": "100 100 010 001 001", "$": "011 110 010 011 110",
    ">": "100 010 001 010 100", "<": "001 010 100 010 001", "!": "1 1 1 0 1", "?": "110 001 010 000 010",
    "(": "01 10 10 10 01", ")": "10 01 01 01 10", "[": "11 10 10 10 11", "]": "11 01 01 01 11",
    "+": "000 010 111 010 000", "#": "101 111 101 111 101", "*": "000 101 010 101 000",
    "=": "000 111 000 111 000", "'": "1 1 0 0 0", '"': "101 101 000 000 000", "&": "010 101 010 101 011",
    "@": "111 101 111 100 011", "|": "1 1 1 1 1", "%": "101 001 010 100 101", "~": "0000 0101 1010 0000 0000",
    "^": "010 101 000 000 000",
}
FONT = {k: [r for r in v.split(" ")] for k, v in _F.items()}
_SUB = {"·": "-", "—": "-", "–": "-", "→": ">", "★": "*", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "..."}


def norm(s: str) -> str:
    s = "".join(_SUB.get(ch, ch) for ch in s).upper()
    return "".join(ch if ch in FONT else "?" for ch in s)


def text_width(s: str) -> int:
    s = norm(s)
    return sum(len(FONT[ch][0]) + 1 for ch in s) - 1 if s else 0


def wrap(s: str, max_w: int) -> list[str]:
    lines, cur = [], ""
    for word in s.split():
        cand = f"{cur} {word}".strip()
        if text_width(cand) > max_w and cur:
            lines.append(cur)
            cur = word
        else:
            cur = cand
    return lines + ([cur] if cur else [])


def fit(s: str, max_w: int) -> str:
    if text_width(s) <= max_w:
        return s
    while s and text_width(s + "...") > max_w:
        s = s[:-1]
    return s.rstrip() + "..."


# ───────────────────────── layers ─────────────────────────
class Layer:
    def __init__(self, unit=4, cls=None, style=None, clip=None, opacity=None):
        self.u, self.cls, self.style, self.clip, self.opacity = unit, cls, style, clip, opacity
        self.px: dict[tuple[int, int], str] = {}
        self.segs: list = []          # frozen pixel dicts and dither regions, in paint order
        self.patterns: set = set()

    # primitives (coordinates are in this layer's grid)
    def dot(self, x, y, c):
        if c is None:
            self.px.pop((x, y), None)
        else:
            self.px[(int(x), int(y))] = c

    def rect(self, x, y, w, h, c):
        for yy in range(int(y), int(y + h)):
            for xx in range(int(x), int(x + w)):
                self.dot(xx, yy, c)

    def frame(self, x, y, w, h, c):
        self.rect(x, y, w, 1, c); self.rect(x, y + h - 1, w, 1, c)
        self.rect(x, y, 1, h, c); self.rect(x + w - 1, y, 1, h, c)

    def line(self, x0, y0, x1, y1, c):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.dot(x0, y0, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy; x0 += sx
            if e2 <= dx:
                err += dx; y0 += sy

    def disc(self, cx, cy, r, c, ry=None):
        ry = ry or r
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                if ((x - cx) / (r + .5)) ** 2 + ((y - cy) / (ry + .5)) ** 2 <= 1:
                    self.dot(x, y, c)

    def sprite(self, x, y, rows, pal, scale=1):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != "." and ch in pal:
                    self.rect(x + i * scale, y + j * scale, scale, scale, pal[ch])

    def text(self, x, y, s, c, shadow=None, spacing=1):
        s = norm(s)
        cx = x
        for ch in s:
            g = FONT[ch]
            for j, row in enumerate(g):
                for i, bit in enumerate(row):
                    if bit == "1":
                        if shadow:
                            self.dot(cx + i + 1, y + j + 1, shadow)
                        self.dot(cx + i, y + j, c)
            cx += len(g[0]) + spacing
        return cx - x - spacing

    def vtext(self, x, y, s, c):
        """Stacked vertical text (one glyph per row)."""
        for k, ch in enumerate(norm(s)):
            w = len(FONT[ch][0])
            self.text(x + (3 - w) // 2, y + k * 6, ch, c)

    def dither(self, x, y, w, h, c, phase=0):
        """Checkerboard shading, emitted as one rect with an SVG pattern (keeps files small)."""
        if self.px:
            self.segs.append(("px", self.px))
            self.px = {}
        fill, op = (c.split("@") + [None])[:2]
        pid = f"d{self.u}{phase}{fill.lstrip('#')}{(op or '').replace('.', '')}"
        self.patterns.add((pid, self.u, phase, fill, op))
        self.segs.append(("dith", (x, y, w, h, pid)))

    # output
    def svg(self) -> str:
        parts = []
        for kind, val in self.segs + [("px", self.px)]:
            if kind == "px":
                parts.append(self._px_svg(val))
            else:
                x, y, w, h, pid = val
                u = self.u
                parts.append(f'<rect x="{x * u}" y="{y * u}" width="{w * u}" height="{h * u}" fill="url(#{pid})"/>')
        body = "".join(parts)
        if not body:
            return ""
        attrs = ""
        if self.cls:
            attrs += f' class="{self.cls}"'
        if self.style:
            attrs += f' style="{self.style}"'
        if self.clip:
            attrs += f' clip-path="url(#{self.clip})"'
        if self.opacity is not None:
            attrs += f' opacity="{self.opacity}"'
        return f"<g{attrs}>{body}</g>"

    def _px_svg(self, px) -> str:
        if not px:
            return ""
        self_px = px
        runs = []  # (x, y, len, color)
        by_row: dict[int, list[int]] = {}
        for (x, y) in self_px:
            by_row.setdefault(y, []).append(x)
        for y in sorted(by_row):
            xs = sorted(by_row[y])
            start = prev = xs[0]
            col = self_px[(start, y)]
            for x in xs[1:] + [None]:
                if x is not None and x == prev + 1 and self_px[(x, y)] == col:
                    prev = x
                    continue
                runs.append((start, y, prev - start + 1, col))
                if x is not None:
                    start = prev = x
                    col = self_px[(x, y)]
        # vertical merge of identical runs
        open_: dict[tuple, list] = {}
        rects = []
        for (x, y, ln, col) in runs:
            key = (x, ln, col)
            r = open_.get(key)
            if r and r[1] + r[3] == y:
                r[3] += 1
            else:
                r = [x, y, ln, 1, col]
                open_[key] = r
                rects.append(r)
        u = self.u
        out = []
        for x, y, w, h, col in rects:
            fill, op = (col.split("@") + [None])[:2]
            o = f' fill-opacity="{op}"' if op else ""
            out.append(f'<rect x="{x * u}" y="{y * u}" width="{w * u}" height="{h * u}" fill="{fill}"{o}/>')
        return "".join(out)


class Scene:
    def __init__(self, w: int, h: int, title: str = ""):
        self.w, self.h, self.title = w, h, title
        self.items: list = []
        self.css: list[str] = []
        self.defs: list[str] = []

    def layer(self, unit=4, cls=None, style=None, clip=None, opacity=None) -> Layer:
        lyr = Layer(unit, cls, style, clip, opacity)
        self.items.append(lyr)
        return lyr

    def raw(self, s: str):
        self.items.append(s)

    def clip_rect(self, cid, x, y, w, h):
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')

    def render(self) -> str:
        body = "".join(i if isinstance(i, str) else i.svg() for i in self.items)
        pats = {p for i in self.items if not isinstance(i, str) for p in i.patterns}
        for pid, u, phase, fill, op in sorted(pats, key=str):
            o = f' fill-opacity="{op}"' if op else ""
            a, b = ((0, 0), (u, u)) if phase == 0 else ((u, 0), (0, u))
            self.defs.append(f'<pattern id="{pid}" width="{2 * u}" height="{2 * u}" patternUnits="userSpaceOnUse">'
                             f'<rect x="{a[0]}" y="{a[1]}" width="{u}" height="{u}" fill="{fill}"{o}/>'
                             f'<rect x="{b[0]}" y="{b[1]}" width="{u}" height="{u}" fill="{fill}"{o}/></pattern>')
        t = f"<title>{html.escape(self.title)}</title>" if self.title else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" shape-rendering="crispEdges" role="img">{t}'
                f'<defs>{"".join(self.defs)}</defs><style>{BASE_CSS}{"".join(self.css)}</style>{body}</svg>')


# Shared animation vocabulary. steps() keeps motion "pixel-snappy".
BASE_CSS = """
.blink{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.twinkle{animation:tw 3s steps(1) infinite}
@keyframes tw{0%,100%{opacity:1}40%{opacity:.25}70%{opacity:.7}}
.frameA{animation:fa .6s steps(1) infinite}.frameB{animation:fb .6s steps(1) infinite}
@keyframes fa{50%{opacity:0}}@keyframes fb{0%{opacity:0}50%{opacity:1}}
.slowA{animation:fa 1.6s steps(1) infinite}.slowB{animation:fb 1.6s steps(1) infinite}
.glow{animation:glow 3.2s ease-in-out infinite}
@keyframes glow{0%,100%{opacity:.55}50%{opacity:1}}
.flicker{animation:flick 7s steps(1) infinite}
@keyframes flick{0%,100%{opacity:1}3%{opacity:.35}4%{opacity:1}5%{opacity:.5}6%{opacity:1}61%{opacity:1}62%{opacity:.6}63%{opacity:1}}
.bob{animation:bob 2.4s steps(1) infinite}
@keyframes bob{50%{transform:translateY(4px)}}
.float{animation:float 3s steps(4) infinite}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
.rgb{animation:rgb 4s steps(8) infinite}
@keyframes rgb{0%,100%{fill:#ff5fa2}25%{fill:#9b5cff}50%{fill:#3ee6ff}75%{fill:#5cff9b}}
"""


def typing_css(name: str, n_chars: int, start: float, dur: float, total: float) -> str:
    """Per-element keyframes: a cover shrinks char-by-char between start and start+dur, then stays
    revealed. Default (no animation) state is fully revealed, so static renderers show the text."""
    a, b = start / total * 100, (start + dur) / total * 100
    return (f".{name}{{transform-box:fill-box;transform-origin:right;transform:scaleX(0);"
            f"animation:{name} {total}s steps({max(n_chars, 1)}) 1 both}}"
            f"@keyframes {name}{{0%,{a:.2f}%{{transform:scaleX(1)}}{b:.2f}%,100%{{transform:scaleX(0)}}}}")
