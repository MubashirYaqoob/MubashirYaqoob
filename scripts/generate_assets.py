#!/usr/bin/env python3
"""Render every pixel-art SVG in assets/ from data/github.json + profile.config.json."""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import random

from pixel import C, Scene, fit, norm, text_width, wrap

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = os.path.join(ROOT, "assets")
CFG = json.load(open(os.path.join(ROOT, "profile.config.json"), encoding="utf-8"))
D = json.load(open(os.path.join(ROOT, "data", "github.json"), encoding="utf-8"))
REPOS = {r["name"]: r for r in D["repos"]}
LANG_FALLBACK = {"Python": "#3572A5", "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
                 "CSS": "#663399", "Dart": "#00B4AB", "C++": "#f34b7d", "Java": "#b07219"}


def save(rel, scene: Scene):
    path = os.path.join(A, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(scene.render())
    return rel


def lang_color(name):
    return (D.get("language_colors") or {}).get(name) or LANG_FALLBACK.get(name) or "#8a8fb3"


def lum(hexc):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return .2126 * r + .7152 * g + .0722 * b


def shade(hexc, k):
    h = hexc.lstrip("#")
    rgb = [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    rgb = [max(0, min(255, int(v * k if k < 1 else v + (255 - v) * (k - 1)))) for v in rgb]
    return "#%02x%02x%02x" % tuple(rgb)


def is_night():
    w = D.get("weather")
    if w:
        return not w["is_day"]
    h = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=CFG.get("timezone_offset_hours", 0))).hour
    return h < 6 or h >= 18


def weather_kind():
    return (D.get("weather") or {}).get("kind", "clear")


def calendar_stats():
    cal = D.get("calendar")
    if not cal:
        return None
    days = cal["days"]
    longest = cur = 0
    for _, c in days:
        cur = cur + 1 if c else 0
        longest = max(longest, cur)
    active = sum(1 for _, c in days if c)
    return {"total": cal["total"], "longest": longest, "active": active, "span": len(days)}


# ───────────────────────── sprites ─────────────────────────
ICONS = {
    "snake": (["..bbbb....", ".bwbbbb...", ".bbbbbb...", "....bbb...", ".bbbbbbyy.", ".bbbyyyyy.",
               "...yyy....", "...yyyyyy.", "...yyyywy.", "....yyyy.."], {"b": "#3776ab", "y": "#ffd43b", "w": "#ffffff"}),
    "bolt": ([".....gggg.", "....gggg..", "...gggg...", "..gggg....", ".gggggggg.", "....gggg..",
              "...gggg...", "..gggg....", ".ggg......", ".gg......."], {"g": "#1fd1b9"}),
    "next": (["..kkkkkk..", ".kkkkkkkk.", "kkwkkkkwkk", "kkwwkkkwkk", "kkwkwkkwkk", "kkwkkwkwkk",
              "kkwkkkwwkk", "kkwkkkkwwk", ".kkkkkkkk.", "..kkkkkk.."], {"k": "#24243a", "w": "#ffffff"}),
    "ts": (["bbbbbbbbbb"] * 4 + ["bwwwbbwwwb", "bbwbbwbbbb", "bbwbbbwwbb", "bbwbbbbbwb", "bbwbbwwwbb", "bbbbbbbbbb"],
           {"b": "#3178c6", "w": "#ffffff"}),
    "db": (["..gggggg..", ".gGGGGGGg.", ".gggggggg.", ".gGGGGGGg.", ".gggggggg.", ".gGGGGGGg.", ".gggggggg.",
            ".gGGGGGGg.", ".gggggggg.", "..gggggg.."], {"G": "#3ecf8e", "g": "#1f7a55"}),
    "flutter": (["......cc..", ".....cc...", "....cc....", "...cc.....", "..cc..cc..", ".cc..cc...", "..cc.cc...",
                 "...cdd....", "....dd....", ".....dd..."], {"c": "#54c5f8", "d": "#1e88e5"}),
    "spark": (["....pp....", "....pp....", "...pppp...", "..pppwpp..", "pppppwpppp", "ppppwppppp", "..ppwppp..",
               "...pppp...", "....pp....", "....pp...."], {"p": "#8e9bff", "w": "#d6dcff"}),
    "llama": ([".w...w....", ".ww..ww...", ".wwwwww...", "wwkwwkww..", "wwwwwwww..", ".wwwnnww..", "..wwwwww..",
               "..wwwwww..", "..ww..ww..", "..ww..ww.."], {"w": "#f2f2f7", "k": "#111111", "n": "#ffb3c6"}),
    "cube": (["....aa....", "..aaaaaa..", "aaaaaaaaaa", "baaaaaaaac", "bbbaaaaccc", "bbbbbccccc", "bbbbbccccc",
              "bbbbbccccc", "..bbbccc..", "....bc...."], {"a": "#c9a6ff", "b": "#9b5cff", "c": "#5b3a9c"}),
    "doc": ([".aaaaaa...", ".abbbbaa..", ".abbbbaaa.", ".abccccba.", ".abbbbbba.", ".abccccba.", ".abbbbbba.",
             ".abcccbba.", ".abbbbbba.", ".aaaaaaaa."], {"a": "#26283f", "b": "#eceaff", "c": "#8a8fb3"}),
    "cap": (["..........", "....aa....", "..aaaaaa..", "aaaaaaaaaa", "..aaaaaa.y", "...cccc..y", "...cccc..y",
             "....cc..yy", "..........", ".........."], {"a": "#2a2d5a", "c": "#3b3f5c", "y": "#ffe066"}),
    "shield": ([".aaaaaaaa.", "abbbbcccca", "abbbbcccca", "abbbwcccca", "abwbwwccca", ".abwwwcca.", ".abbwccca.",
                "..abbcca..", "...abca...", "....aa...."], {"a": "#1a1b2e", "b": "#34c26f", "c": "#1f7a49", "w": "#ffffff"}),
    "play": (["..........", ".aaaaaaaa.", "aaaaaaaaaa", "aaabaaaaaa", "aaabbbaaaa", "aaabbbbbaa", "aaabbbaaaa",
              "aaabaaaaaa", "aaaaaaaaaa", ".aaaaaaaa."], {"a": "#ff3b3b", "b": "#ffffff"}),
    "notes": (["aaaaaaaa..", "abbbbbba..", "abccccba..", "abbbbbba..", "abcccbba..", "abbbbbba.d", "abccccbadd",
               "abbbbbbdd.", "aaaaaaddd.", "......dd.."], {"a": "#26283f", "b": "#fff3c4", "c": "#c46a1e", "d": "#ff9f43"}),
    "chat": ([".aaaaaaaa.", "abbbbbbbba", "abbbbbbbba", "abcbbcbbca", "abbbbbbbba", "abbbbbbbba", ".aaabaaaa.",
              "...aba....", "....aa....", ".........."], {"a": "#1a8fb3", "b": "#a6f5ff", "c": "#1a1b2e"}),
    "bag": (["...aaaa...", "..a....a..", "..a....a..", "aaaaaaaaaa", "abbbbbbbba", "abbbbbbbba", "abbbcbbbba",
             "abbbbbbbba", "abbbbbbbba", "aaaaaaaaaa"], {"a": "#b8306e", "b": "#ff5fa2", "c": "#ffffff"}),
    "octo": ([".w......w.", ".ww....ww.", ".wwwwwwww.", "wwwwwwwwww", "wwkwwwwkww", "wwwwwwwwww", ".wwwwwwww.",
              "..wwwwww..", ".w.wwww...", "..w.ww.w.."], {"w": "#eceaff", "k": "#161a3d"}),
    "home": (["....rr....", "...rrrr...", "..rrrrrr..", ".rrrrrrrr.", "rrrrrrrrrr", ".wwwwwwww.", ".wwkkwwbw.",
              ".wwkkwwww.", ".wwkkwwww.", ".wwkkwwww."], {"r": "#ff5f5f", "w": "#eceaff", "k": "#6b4a35", "b": "#3ee6ff"}),
    "in": (["bbbbbbbbbb", "bwwbbbbbbb", "bbbbbbbbbb", "bwwbwwwwbb", "bwwbwwbwwb", "bwwbwwbwwb", "bwwbwwbwwb",
            "bwwbwwbwwb", "bbbbbbbbbb", "bbbbbbbbbb"], {"b": "#0a66c2", "w": "#ffffff"}),
    "mail": (["..........", "wwwwwwwwww", "wkwwwwwwkw", "wwkwwwwkww", "wwwkwwkwww", "wwwwkkwwww", "wwwwwwwwww",
              "wwwwwwwwww", "wwwwwwwwww", ".........."], {"w": "#eceaff", "k": "#ff5fa2"}),
    "star": (["....yy....", "....yy....", "...yyyy...", "yyyyyyyyyy", ".yyyyyyyy.", "..yyyyyy..", "..yyyyyy..",
              ".yyy..yyy.", ".yy....yy.", ".........."], {"y": "#ffe066"}),
    "fork": ([".cc....cc.", ".cc....cc.", "..c....c..", "..c....c..", "...c..c...", "....cc....", "....cc....",
              "....cc....", "...cccc...", "...cccc..."], {"c": "#3ee6ff"}),
    "heart": (["..........", ".rr...rr..", "rrrr.rrrr.", "rwrrrrrrr.", "rrrrrrrrr.", ".rrrrrrr..", "..rrrrr...",
               "...rrr....", "....r.....", ".........."], {"r": "#ff5fa2", "w": "#ffffff"}),
    "chest": (["..........", ".wwwwwwww.", "wbbbbbbbbw", "wbbbbbbbbw", "wwwwyywwww", "wbbbyybbbw", "wbbbbbbbbw",
               "wbbbbbbbbw", "wwwwwwwwww", ".........."], {"w": "#4a3224", "b": "#8a6246", "y": "#ffe066"}),
    "sprout": (["..........", ".gg....gg.", "gggg..gggg", ".gggggggg.", "....gg....", "....g.....", "....g.....",
                ".bbbbbbbb.", "..bbbbbb..", "..bbbbbb.."], {"g": "#5cff9b", "b": "#8a6246"}),
    "flame": (["....o.....", "...oo.....", "...ooo..o.", "..ooooooo.", "..ooyyooo.", ".oooyyyoo.", ".ooyyyyyo.",
               ".ooyyyyoo.", "..ooyyoo..", "...oooo..."], {"o": "#ff9f43", "y": "#ffe066"}),
    "cal": ([".r..r..r..", "rrrrrrrrrr", "rrrrrrrrrr", "wwwwwwwwww", "wkwkwkwkww", "wwwwwwwwww", "wkwkwkwkww",
             "wwwwwwwwww", "wkwkwwwwww", "wwwwwwwwww"], {"r": "#ff5f5f", "w": "#eceaff", "k": "#5a5f80"}),
    "folder": (["yyyy......", "yyyyyyyyyy", "yYYYYYYYYy", "yYYYYYYYYy", "yYYYYYYYYy", "yYYYYYYYYy", "yYYYYYYYYy",
                "yYYYYYYYYy", "yyyyyyyyyy", ".........."], {"y": "#c46a1e", "Y": "#ffc078"}),
}

# front-facing portrait (20 wide)
FACE = [
    ".....pppppppppp.....",
    "...pphhhhhhhhhhpp...",
    "..phhhHHhhhhhhhhhp..",
    "..phhHhhhhhhhhhhhp..",
    ".phhhhhhhhhhhhhhhhp.",
    ".phhhkkhhhhhhkkhhhp.",
    "PPhhkkkkkkkkkkkkhhPP",
    "PPhkkkkkkkkkkkkkkhPP",
    "PcKkkwekkkkkkwekkKcP",
    "PPKkkeekkkkkkeekkKPP",
    "PPkkkkkkkkkkkkkkkkPP",
    ".pkkkkkkkKKkkkkkkkp.",
    "..kkkkkkkkkkkkkkkk..",
    "..kkkkkkmmmmkkkkkk..",
    "...kkkkkkmmkkkkkk...",
    "....KkkkkkkkkkkK....",
    ".....KKkkkkkkKK.....",
    "......sskkkkss......",
    "...ssssSkkkkSssss...",
    ".sssssssSSSSsssssss.",
    "sssssSsssssssssSssss",
    "sssssSssccssssSsssss",
]
FACE_PAL = {"p": C["purple"], "P": C["purpleD"], "c": C["cyan"], "h": C["hair"], "H": C["hairL"], "k": C["skin"],
            "K": C["skinD"], "e": "#1a1420", "w": "#ffffff", "m": "#a0523d", "s": C["hoodie"], "S": C["hoodieL"]}

HEAD_BACK = [
    "...pppppp...",
    "..phhhhhhp..",
    ".phhHHhhhhp.",
    ".phHhhhhhhp.",
    ".hhhhhhhhhh.",
    "PPhhhhhhhhPP",
    "PchhhhhhhhcP",
    "PPhhhhhhhhPP",
    ".Khhhhhhhhk.",
    "..hhhhhhhh..",
    "...hhhhhh...",
    "....kkkk....",
    "....kkkk....",
]

WALKER = [
    "..hhhh...",
    ".hhhhhh..",
    ".hhkkkk..",
    "..kkkek..",
    "..kkkkk..",
    "...kk....",
    "..ssss...",
    ".sssssww.",
    ".sssss.ww",
    "..ssss.ww",
]
WALK_A = ["..d..d...", "..d..d...", ".ee..ee.."]
WALK_B = ["...dd....", "...dd....", "...ee...."]
WALK_PAL = {"h": C["hair"], "k": C["skin"], "e": "#2a1d17", "s": C["hoodie"], "w": C["metalL"], "d": "#26283f"}


def icon(layer, x, y, name, scale=1):
    rows, pal = ICONS.get(name, ICONS["folder"])
    layer.sprite(x, y, rows, pal, scale)


def panel(lyr, x, y, w, h, fill=C["night"], edge=C["white"], edge2=C["purpleD"]):
    """RPG window: dark outline, light border, inner accent, cut corners."""
    lyr.rect(x + 1, y, w - 2, h, C["ink"]); lyr.rect(x, y + 1, w, h - 2, C["ink"])
    lyr.rect(x + 1, y + 1, w - 2, h - 2, edge)
    lyr.rect(x + 2, y + 2, w - 4, h - 4, edge2)
    lyr.rect(x + 3, y + 3, w - 6, h - 6, fill)


def sparkle(lyr, x, y, c=C["white"]):
    for dx, dy in ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1)):
        lyr.dot(x + dx, y + dy, c)


def starfield(s, w, h, n, seed, colors=(C["white"], C["cyanL"], C["purpleL"])):
    rnd = random.Random(seed)
    for k in range(3):
        lyr = s.layer(4, cls="twinkle", style=f"animation-delay:-{k * 1.1:.1f}s")
        for _ in range(n // 3):
            lyr.dot(rnd.randrange(w), rnd.randrange(h), rnd.choice(colors))


def walker(s, y, dur=26, delay=0.0, width=960):
    """Little me walking across the scene (two-frame walk cycle)."""
    name = f"walk{int(dur)}"
    s.css.append(f".{name}{{animation:{name} {dur}s steps({int((width + 80) / 4)}) infinite;animation-delay:-{delay}s}}"
                 f"@keyframes {name}{{from{{transform:translateX(-48px)}}to{{transform:translateX({width + 32}px)}}}}")
    s.raw(f'<g class="{name}">')
    body = s.layer(4); body.sprite(0, y, WALKER, WALK_PAL)
    la = s.layer(4, cls="frameA"); la.sprite(0, y + 10, WALK_A, WALK_PAL)
    lb = s.layer(4, cls="frameB"); lb.sprite(0, y + 10, WALK_B, WALK_PAL)
    s.raw("</g>")


# ───────────────────────── hero room ─────────────────────────
def room():
    night, wk = is_night(), weather_kind()
    s = Scene(960, 600, "Pixel-art developer room")
    bg = s.layer(4)
    # wall + wainscot + floor
    bg.rect(0, 0, 240, 104, C["wall"])
    for x in range(0, 240, 24):
        bg.rect(x, 0, 1, 86, C["wall2"])
    bg.dither(0, 0, 240, 3, C["ink"])
    bg.rect(0, 86, 240, 1, C["trim"]); bg.rect(0, 87, 240, 15, C["wall2"])
    for x in range(6, 240, 12):
        bg.rect(x, 89, 1, 12, "#15163a")
    bg.rect(0, 102, 240, 2, C["metalDD"])
    bg.rect(0, 104, 240, 46, C["floor"])
    for i, y in enumerate(range(109, 150, 6)):
        bg.rect(0, y, 240, 1, C["floorline"])
        for x in range((i * 17) % 40, 240, 40):
            bg.rect(x, y - 5, 1, 5, C["floorline"])

    # ── window ──
    WX, WY, WW, WH = 12, 14, 60, 46
    if wk == "rain":
        bands = ["#121733", "#181f40", "#20284d"] if night else ["#5f7391", "#7489a6", "#8fa2bb"]
    elif night:
        bands = ["#090d28", "#0f1542", "#18205c"]
    else:
        bands = ["#4f9cf0", "#73b4f5", "#a3d3ff"]
    sky = s.layer(4)
    sky.rect(WX, WY, WW, 15, bands[0]); sky.rect(WX, WY + 15, WW, 14, bands[1]); sky.rect(WX, WY + 29, WW, 17, bands[2])
    sky.dither(WX, WY + 14, WW, 2, bands[1]); sky.dither(WX, WY + 28, WW, 2, bands[2])
    if night:
        if wk != "rain":
            rnd = random.Random(7)
            for k in range(3):
                st = s.layer(4, cls="twinkle", style=f"animation-delay:-{k}s")
                for _ in range(8):
                    st.dot(WX + rnd.randrange(WW), WY + rnd.randrange(30), rnd.choice([C["white"], C["cyanL"], C["purpleL"]]))
        sky.disc(60, 23, 4, "#f4e9c1"); sky.dot(59, 22, "#d8caa0"); sky.dot(61, 25, "#d8caa0"); sky.dot(62, 21, "#d8caa0")
    else:
        sky.disc(58, 23, 4, "#ffe066")
        rays = s.layer(4, cls="twinkle")
        for dx, dy in ((0, -6), (0, 6), (-6, 0), (6, 0), (-4, -4), (4, 4), (-4, 4), (4, -4)):
            rays.dot(58 + dx, 23 + dy, "#ffe066")
    # skyline
    sk = s.layer(4)
    lit = s.layer(4)
    blink = s.layer(4, cls="slowA")
    rnd = random.Random(3)
    bx = WX
    bcol = "#0b0f26" if night else "#4a5d8f"
    while bx < WX + WW:
        bw, bh = rnd.randint(5, 9), rnd.randint(7, 17)
        sk.rect(bx, WY + WH - bh, bw, bh, bcol)
        if bh > 12:
            sk.rect(bx + bw // 2, WY + WH - bh - 3, 1, 3, bcol)
            (blink if night else lit).dot(bx + bw // 2, WY + WH - bh - 3, C["red"])
        for yy in range(WY + WH - bh + 2, WY + WH - 1, 3):
            for xx in range(bx + 1, bx + bw - 1, 2):
                r = rnd.random()
                if night and r < .35:
                    (blink if r < .06 else lit).dot(xx, yy, "#ffd36b")
                elif not night and r < .25:
                    lit.dot(xx, yy, "#8fb3ff")
        bx += bw + rnd.randint(0, 1)
    # clouds (drifting, clipped to the glass)
    s.clip_rect("win", WX * 4, WY * 4, WW * 4, WH * 4)
    s.css.append(".drift1{animation:drift 46s steps(130) infinite}.drift2{animation:drift 70s steps(130) infinite;animation-delay:-30s}"
                 "@keyframes drift{from{transform:translateX(-260px)}to{transform:translateX(260px)}}")
    ccol = ("#2a3166", "#232a58") if night and wk != "rain" else ("#3a4170", "#2c3360") if night else \
        ("#c9d3e3", "#aab6c9") if wk == "rain" else ("#f4f7ff", "#d6e2f5")
    for cls, (cx, cy), n in (("drift1", (30, 22), 1), ("drift2", (52, 34), 2)):
        cl = s.layer(4, cls=cls, clip="win")
        for k in range(n + (2 if wk in ("rain", "cloudy") else 0)):
            ox = cx + k * 22 - 10
            cl.disc(ox, cy, 6, ccol[1], ry=2); cl.disc(ox + 1, cy - 1, 5, ccol[0], ry=2); cl.disc(ox + 3, cy - 3, 3, ccol[0])
    if wk in ("rain", "snow"):
        s.css.append(".rain{animation:rain .45s steps(3) infinite}@keyframes rain{from{transform:translate(0,-24px)}to{transform:translate(-6px,24px)}}"
                     ".snow{animation:rain 3s steps(12) infinite}")
        rnd = random.Random(11)
        for k in range(2):
            rl = s.layer(4, cls="snow" if wk == "snow" else "rain", clip="win", style=f"animation-delay:-{k * .22:.2f}s")
            for _ in range(28):
                x, y = WX + rnd.randrange(WW + 6), WY - 6 + rnd.randrange(WH + 12)
                if wk == "snow":
                    rl.dot(x, y, "#ffffff")
                else:
                    rl.dot(x, y, "#9fbfff@0.8"); rl.dot(x - 1, y + 1, "#9fbfff@0.5")
    # frame, cross bars, glare, sill
    fr = s.layer(4)
    fr.frame(WX - 2, WY - 2, WW + 4, WH + 4, C["woodD"]); fr.frame(WX - 1, WY - 1, WW + 2, WH + 2, C["wood"])
    fr.rect(WX + 29, WY, 2, WH, C["wood"]); fr.rect(WX, WY + 22, WW, 2, C["wood"])
    for k in range(4):
        fr.dot(WX + 3 + k, WY + 6 - k, "#ffffff@0.18"); fr.dot(WX + 33 + k, WY + 30 - k, "#ffffff@0.12")
    fr.rect(WX - 4, WY + WH + 2, WW + 8, 2, C["woodL"]); fr.rect(WX - 4, WY + WH + 4, WW + 8, 1, C["woodD"])
    # sill plant
    fr.rect(18, WY + WH - 1, 5, 3, C["orangeD"]); fr.rect(18, WY + WH - 1, 5, 1, C["orange"])
    for dx, dy, c in ((0, -2, C["greenM"]), (1, -3, C["green"]), (2, -4, C["greenM"]), (3, -3, C["green"]), (4, -2, C["greenD"]), (2, -2, C["greenD"])):
        fr.dot(18 + dx, WY + WH - 1 + dy, c)
    # curtains + rod
    fr.rect(4, 9, 78, 1, C["metalL"]); fr.rect(3, 8, 2, 3, C["metalL"]); fr.rect(81, 8, 2, 3, C["metalL"])
    for cx0 in (4, 73):
        for i in range(8):
            col = C["purpleD"] if i % 3 == 0 else "#6b45b5" if i % 3 == 1 else "#7c55c9"
            fr.rect(cx0 + i, 10, 1, 58 + (i % 2), col)
        fr.rect(cx0, 44, 8, 2, C["orangeD"])
    # weather tag
    w = D.get("weather")
    if w:
        tag = f"{w.get('city') or ''} {round(w['temp_c'])}C {w['kind']}".strip()
        tl = s.layer(2); tl.text(84 - text_width(tag) // 2, 142, tag, C["gray"])

    # ── neon sign ──
    sign = "<" + CFG["name"] + "/>"
    sw = text_width(sign)
    sx = 134 - sw // 2
    glow = s.layer(4, cls="flicker")
    tmp = s.layer(4)  # scratch to compute glyph pixels
    tmp.text(sx, 3, sign, "x")
    pts = list(tmp.px)
    tmp.px.clear()
    for (x, y) in pts:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                glow.dot(x + dx, y + dy, "#3ee6ff@0.22")
    for (x, y) in pts:
        glow.dot(x, y, C["cyanL"])
    sub = " - ".join(CFG["roles"])
    sl = s.layer(2, cls="glow")
    sl.text(268 - text_width(sub) // 2, 22, sub, C["pink"])

    # ── chalkboard: interests ──
    BX, BY, BW, BH = 96, 18, 76, 26
    cb = s.layer(4)
    cb.rect(BX, BY, BW, BH, C["woodD"]); cb.rect(BX + 1, BY + 1, BW - 2, BH - 2, "#1d3832")
    cb.dither(BX + 1, BY + 1, BW - 2, BH - 2, "#21403a")
    cb.rect(BX + 4, BY + BH, BW - 8, 1, C["woodL"]); cb.rect(BX + 10, BY + BH - 1, 3, 1, C["white"]); cb.rect(BX + 16, BY + BH - 1, 2, 1, C["pink"])
    ct = s.layer(2)
    ct.text((BX + 3) * 2, (BY + 2) * 2 + 1, "AI LAB // CURRENTLY EXPLORING", C["yellow"])
    lines, cur = [], ""
    for it in CFG["interests"]:
        cand = f"{cur} - {it}" if cur else it
        if text_width(cand) > (BW - 6) * 2 and cur:
            lines.append(cur); cur = it
        else:
            cur = cand
    lines.append(cur)
    for i, ln in enumerate(lines[:5]):
        ct.text((BX + 3) * 2, (BY + 2) * 2 + 10 + i * 8, ln, [C["white"], C["cyanL"], C["purpleL"], C["green"]][i % 4])

    # ── posters + clock ──
    po = s.layer(4)
    po.rect(83, 22, 11, 16, C["purpleD"]); po.frame(83, 22, 11, 16, C["ink"]); po.dot(83, 22, C["white"]); po.dot(93, 22, C["white"])
    pt = s.layer(2); pt.text(170, 52, "</>", C["cyanL"]); pt.text(170, 62, "GIT", C["orangeL"]); pt.text(170, 68, "PUSH", C["orangeL"])
    po.rect(216, 8, 20, 30, "#141633"); po.frame(216, 8, 20, 30, C["ink"]); po.dot(216, 8, C["white"]); po.dot(235, 8, C["white"])
    po.rect(219, 12, 7, 7, "#3776ab"); po.rect(226, 19, 7, 7, "#ffd43b"); po.rect(222, 15, 8, 8, "#2b5b84")
    po.dot(220, 13, C["white"]); po.dot(231, 24, C["white"])
    pt.text(436, 58, "PYTHON", C["yellow"]); pt.text(440, 66, "FOREVER", C["gray"])
    # clock
    ck = s.layer(4)
    ck.disc(202, 22, 6, C["ink"]); ck.disc(202, 22, 5, C["white"]); ck.dot(202, 17, C["red"])
    for dx, dy in ((0, -4), (4, 0), (0, 4), (-4, 0)):
        ck.dot(202 + dx, 22 + dy, C["grayD"])
    ck.rect(202, 20, 1, 3, C["ink"])  # hour hand
    s.css.append(".clk{animation:clk 8s steps(1) infinite}@keyframes clk{0%,24.9%{opacity:1}25%,100%{opacity:0}}")
    for k, pts_ in enumerate(([(202, 19), (202, 18)], [(203, 22), (204, 22), (205, 22)], [(202, 23), (202, 24), (202, 25)], [(201, 22), (200, 22), (199, 22)])):
        hand = s.layer(4, cls="clk", style=f"animation-delay:{k * 2 - 8}s")
        for p in pts_:
            hand.dot(*p, C["red"])

    # ── bookshelf ──
    sh = s.layer(4)
    SX, SY, SW, SH = 186, 46, 50, 60
    sh.rect(SX, SY, SW, SH, C["woodD"]); sh.rect(SX + 2, SY + 2, SW - 4, SH - 4, "#22170f")
    for yy in (SY + 16, SY + 32, SY + 48):
        sh.rect(SX + 2, yy, SW - 4, 2, C["wood"]); sh.rect(SX + 2, yy, SW - 4, 1, C["woodL"])
    sh.rect(SX, SY, SW, 1, C["woodL"])
    # shelf 1: language books proportional to real byte share
    langs = sorted(D["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    bx = SX + 3
    rnd = random.Random(5)
    for name, v in langs:
        n = max(1, round(v / total * 12))
        for _ in range(n):
            if bx > SX + SW - 6:
                break
            bw, bh = rnd.choice((3, 3, 4)), rnd.randint(10, 13)
            col = lang_color(name)
            sh.rect(bx, SY + 16 - bh, bw, bh, col)
            sh.rect(bx, SY + 16 - bh + 2, bw, 1, shade(col, .6)); sh.rect(bx, SY + 13, bw, 1, shade(col, .6))
            sh.rect(bx, SY + 16 - bh, 1, bh, shade(col, 1.25))
            bx += bw
        if bx > SX + SW - 6:
            break
    sh.rect(bx + 1, SY + 6, 1, 10, C["metalL"]); sh.rect(bx + 1, SY + 15, 3, 1, C["metalL"])  # bookend
    # shelf 2: AI corner (robot figurine, glowing brain jar, LLM/RAG/AGENTS books)
    sh.rect(SX + 4, SY + 24, 6, 5, C["metalL"]); sh.rect(SX + 5, SY + 25, 4, 2, C["screen"])
    sh.rect(SX + 5, SY + 29, 4, 3, C["metal"]); sh.rect(SX + 6, SY + 22, 1, 2, C["metalL"])
    ey = s.layer(4, cls="blink"); ey.dot(SX + 5, SY + 25, C["cyan"]); ey.dot(SX + 8, SY + 25, C["cyan"]); ey.dot(SX + 6, SY + 21, C["red"])
    jar = s.layer(4, cls="glow")
    jar.rect(SX + 12, SY + 21, 8, 11, "#a6f5ff@0.25"); jar.rect(SX + 12, SY + 20, 8, 1, C["metalL"])
    jar.disc(SX + 16, SY + 26, 2, C["pink"]); jar.dot(SX + 15, SY + 25, "#ffc2dd"); jar.dot(SX + 17, SY + 27, C["pinkD"])
    for k, (lbl, col) in enumerate((("AGENTS", C["purple"]), ("RAG", C["cyanD"]), ("LLM", C["orangeD"]))):
        yy = SY + 29 - k * 3
        ww = 24 - k * 2
        sh.rect(SX + 22, yy, ww, 3, col); sh.rect(SX + 22, yy, ww, 1, shade(col, 1.3))
        bt = s.layer(2); bt.text((SX + 24) * 2, yy * 2 + 1, lbl, C["white"])
    # shelf 3: project objects — GEN3D cube, mini server, cactus, cartridge
    icon(sh, SX + 3, SY + 37, "cube")
    sh.rect(SX + 15, SY + 39, 8, 9, C["metalDD"]); sh.frame(SX + 15, SY + 39, 8, 9, C["metal"])
    led = s.layer(4, cls="blink")
    for k in range(3):
        led.dot(SX + 17 + k * 2, SY + 41, [C["green"], C["cyan"], C["orange"]][k])
    led2 = s.layer(4, cls="slowB")
    for k in range(3):
        led2.dot(SX + 17 + k * 2, SY + 44, [C["cyan"], C["green"], C["pink"]][k])
    sh.rect(SX + 27, SY + 44, 4, 4, C["orangeD"]); sh.rect(SX + 28, SY + 38, 2, 6, C["greenM"]); sh.rect(SX + 27, SY + 40, 1, 2, C["greenM"]); sh.rect(SX + 30, SY + 39, 1, 2, C["greenM"])
    sh.rect(SX + 35, SY + 40, 9, 8, C["metal"]); sh.rect(SX + 36, SY + 41, 7, 4, C["purple"]); sh.rect(SX + 37, SY + 46, 5, 1, C["metalD"])
    # drawers
    for k in range(2):
        sh.rect(SX + 3 + k * 22, SY + 51, 21, 7, C["wood"]); sh.frame(SX + 3 + k * 22, SY + 51, 21, 7, C["woodD"])
        sh.rect(SX + 12 + k * 22, SY + 54, 3, 1, C["metalL"])

    # ── big floor plant (left) ──
    pl = s.layer(4, cls="slowA")
    pl2 = s.layer(4, cls="slowB")
    for lyr, off in ((pl, 0), (pl2, 1)):
        for (cx, cy, r, ry, c) in ((8, 82, 5, 3, C["greenD"]), (4, 76, 4, 2, C["greenM"]), (13, 74, 4, 2, C["greenM"]),
                                   (8, 70, 3, 4, C["green"]), (2, 86, 3, 2, C["greenM"]), (15, 84, 4, 2, C["green"]),
                                   (10, 78, 2, 2, C["green"])):
            lyr.disc(cx + (off if cy < 80 else 0), cy, r, c, ry=ry)
    pot = s.layer(4)
    pot.rect(2, 91, 13, 2, "#d07a4a"); pot.rect(3, 93, 11, 13, "#b5633c"); pot.rect(3, 93, 2, 13, "#c96f44"); pot.rect(3, 104, 11, 2, "#8f4c2c")
    pot.rect(8, 86, 1, 5, C["greenD"])

    # ── desk ──
    dk = s.layer(4)
    dk.dither(100, 82, 76, 24, C["ink"])
    dk.rect(82, 78, 98, 1, C["woodL"]); dk.rect(82, 79, 98, 3, C["wood"]); dk.rect(82, 81, 98, 1, C["woodD"])
    dk.rect(84, 82, 16, 24, C["woodD"]); dk.rect(85, 83, 14, 10, C["wood"]); dk.rect(85, 94, 14, 11, C["wood"])
    dk.rect(90, 87, 4, 1, C["metalL"]); dk.rect(90, 99, 4, 1, C["metalL"])
    dk.rect(176, 82, 3, 24, C["woodD"]); dk.rect(177, 82, 1, 24, C["wood"])
    # PC tower with RGB fans
    dk.rect(158, 84, 16, 22, C["metalDD"]); dk.frame(158, 84, 16, 22, C["metal"]); dk.rect(160, 86, 11, 18, "#0d1030")
    fans = s.layer(4, cls="rgb")
    for fy in (90, 99):
        for (dx, dy) in ((-2, -1), (-2, 0), (-2, 1), (2, -1), (2, 0), (2, 1), (-1, -2), (0, -2), (1, -2), (-1, 2), (0, 2), (1, 2)):
            fans.dot(165 + dx, fy + dy, C["purple"])
    fa = s.layer(4, cls="frameA"); fb = s.layer(4, cls="frameB")
    for fy in (90, 99):
        for d in (-1, 0, 1):
            fa.dot(165 + d, fy, C["grayD"]); fa.dot(165, fy + d, C["grayD"])
            fb.dot(165 + d, fy + d, C["grayD"]); fb.dot(165 + d, fy - d, C["grayD"])
    pw = s.layer(4, cls="blink"); pw.dot(172, 86, C["cyan"])
    # lamp + light cone + mug + steam
    lamp = s.layer(4)
    lamp.rect(83, 76, 6, 2, C["metalD"]); lamp.rect(85, 63, 1, 13, C["metalL"]); lamp.line(85, 63, 88, 60, C["metalL"])
    lamp.rect(87, 59, 6, 3, C["orange"]); lamp.rect(87, 59, 6, 1, C["orangeL"]); lamp.rect(88, 62, 4, 1, "#fff3c4")
    cone = s.layer(4, cls="glow")
    for y in range(63, 78):
        half = (y - 62) // 2 + 2
        cone.rect(90 - half, y, half * 2, 1, "#ffc078@0.10")
    mug = s.layer(4)
    mug.rect(89, 73, 5, 5, "#e0e0f0"); mug.rect(89, 75, 5, 1, C["purple"]); mug.rect(90, 73, 3, 1, "#5a3a22")
    mug.dot(94, 74, "#e0e0f0"); mug.dot(95, 75, "#e0e0f0"); mug.dot(94, 76, "#e0e0f0")
    st_a = s.layer(4, cls="slowA"); st_b = s.layer(4, cls="slowB")
    for (x, y) in ((91, 71), (92, 70), (91, 69), (92, 67)):
        st_a.dot(x, y, "#ffffff@0.4")
    for (x, y) in ((92, 71), (91, 70), (92, 68), (91, 66)):
        st_b.dot(x, y, "#ffffff@0.4")
    # monitor glow + main monitor
    mg = s.layer(4, cls="glow"); mg.rect(118, 43, 56, 36, "#3ee6ff@0.06"); mg.rect(120, 45, 52, 32, "#3ee6ff@0.06")
    mon = s.layer(4)
    mon.rect(122, 46, 46, 28, C["metalDD"]); mon.frame(122, 46, 46, 28, C["metal"]); mon.rect(124, 48, 42, 24, C["screen"])
    mon.rect(143, 74, 4, 4, C["metalD"]); mon.rect(137, 77, 16, 1, C["metal"]); mon.dot(164, 72, C["green"])
    # terminal (unit 2): real username + latest public events, typed in a loop
    ev = D["events"][:3]
    term = ["$ WHOAMI", D["login"], "$ GIT LOG --RECENT"]
    term += [fit(f"{e['kind']} {e['repo']}", 84 - 22) for e in ev] or ["(NO PUBLIC EVENTS)"]
    term.append("$ PYTHON AGENT.PY")
    cols = [C["green"], C["white"], C["green"], C["cyanL"], C["cyanL"], C["cyanL"], C["green"]]
    total_t = 16.0
    t = 0.4
    for i, ln in enumerate(term[:7]):
        y = 97 + i * 7
        tl = s.layer(2); w_ = tl.text(249, y, ln, cols[i % len(cols)])
        if 3 <= i < 3 + len(ev):
            md = ev[i - 3]["date"][5:].replace("-", "/")
            tl.text(331 - text_width(md), y, md, C["grayD"])
            w_ = 331 - 249
        dur = max(.3, len(ln) * .07)
        name = f"ty{i}"
        a, b = t / total_t * 100, (t + dur) / total_t * 100
        s.css.append(f".{name}{{transform-box:fill-box;transform-origin:right;transform:scaleX(0);"
                     f"animation:{name} {total_t}s steps({max(len(ln), 1)}) infinite}}"
                     f"@keyframes {name}{{0%,{a:.2f}%{{transform:scaleX(1)}}{b:.2f}%,94%{{transform:scaleX(0)}}96%,100%{{transform:scaleX(1)}}}}")
        cv = s.layer(2, cls=name); cv.rect(248, y - 1, w_ + 2, 7, C["screen"])
        t += dur + .25
    cur = s.layer(2, cls="blink"); cur.rect(249 + text_width(term[min(6, len(term) - 1)]) + 2, 97 + (min(6, len(term) - 1)) * 7, 3, 5, C["green"])
    # second monitor: neural net with travelling signals
    mon.rect(96, 52, 24, 22, C["metalDD"]); mon.frame(96, 52, 24, 22, C["metal"]); mon.rect(98, 54, 20, 18, C["screen"])
    mon.rect(107, 74, 2, 4, C["metalD"]); mon.rect(103, 77, 10, 1, C["metal"])
    L = [[(101, 57), (101, 63), (101, 69)], [(108, 56), (108, 61), (108, 66), (108, 71)], [(115, 60), (115, 67)]]
    nn = s.layer(4)
    for a_, b_ in ((0, 1), (1, 2)):
        for p in L[a_]:
            for q in L[b_]:
                nn.line(*p, *q, "#2d2660")
    s.css.append(".sig{animation:sig 1.8s steps(1) infinite}@keyframes sig{0%,32%{opacity:1}33%,100%{opacity:0}}")
    rnd = random.Random(2)
    for k in range(3):
        sg = s.layer(4, cls="sig", style=f"animation-delay:-{k * .6:.1f}s")
        p, q, r_ = L[0][k], L[1][rnd.randrange(4)], L[2][k % 2]
        sg.line(*p, *q, C["cyan"]); sg.line(*q, *r_, C["pink"])
    for layer_nodes in L:
        for (x, y) in layer_nodes:
            nn.rect(x - 1, y, 3, 1, C["purpleL"]); nn.rect(x, y - 1, 1, 3, C["purpleL"]); nn.dot(x, y, C["white"])
    # keyboard + RGB underglow + mouse
    kb = s.layer(4)
    kb.rect(97, 76, 32, 2, C["metalD"]); kb.dither(98, 76, 30, 2, C["metalL"])
    ug = s.layer(4, cls="rgb"); ug.rect(97, 78, 32, 1, C["pink"])
    kb.rect(131, 77, 10, 1, "#2b2f5c"); kb.rect(135, 76, 2, 1, C["metalL"])

    # ── rug, chair, me ──
    rug = s.layer(4)
    rug.disc(114, 113, 44, "#2c2156", ry=8); rug.disc(114, 113, 41, "#3a2a6b", ry=6)
    rug.dither(82, 109, 64, 8, "#47338a")
    me = s.layer(4)
    me.rect(102, 69, 22, 4, C["hoodie"]); me.rect(108, 68, 10, 2, C["hoodieD"]); me.rect(102, 69, 22, 1, C["hoodieL"])
    me.rect(98, 71, 4, 6, C["hoodie"]); me.rect(124, 71, 4, 6, C["hoodie"])
    head = s.layer(4, cls="bob")
    head.sprite(107, 56, HEAD_BACK, FACE_PAL)
    ha = s.layer(4, cls="frameA"); hb = s.layer(4, cls="frameB")
    ha.rect(98, 77, 3, 1, C["skin"]); ha.rect(125, 76, 3, 1, C["skin"])
    hb.rect(98, 76, 3, 1, C["skin"]); hb.rect(125, 77, 3, 1, C["skin"])
    ch = s.layer(4)
    ch.rect(101, 72, 24, 26, "#17151f"); ch.dot(101, 72, None); ch.dot(124, 72, None)
    ch.rect(103, 73, 2, 24, C["purple"]); ch.rect(121, 73, 2, 24, C["purple"]); ch.rect(105, 73, 1, 24, "#24202f")
    ch.rect(112, 77, 2, 2, C["cyan"])
    ch.rect(96, 86, 5, 2, "#2a2733"); ch.rect(125, 86, 5, 2, "#2a2733"); ch.rect(98, 88, 2, 7, "#2a2733"); ch.rect(126, 88, 2, 7, "#2a2733")
    ch.rect(99, 95, 28, 3, "#1f1c29")
    ch.rect(112, 98, 2, 7, C["metalL"]); ch.rect(102, 104, 22, 1, C["metalD"])
    for x in (102, 112, 122):
        ch.rect(x, 105, 2, 1, "#0a0a12")

    # ── cat ──
    cat = s.layer(4)
    cat.sprite(132, 112, ["....oo..oo....", "...oooooooo...", "..oOoooooOoo..", ".ooooeoooeooo.", ".ooowwwwooooo.",
                         "oooooooooooooo", ".oOoooOoooOoo.", "..oooooooooo.."],
               {"o": "#e8913a", "O": "#b8642a", "w": "#f3e6d0", "e": "#3a2a20"})
    ta = s.layer(4, cls="slowA"); tb = s.layer(4, cls="slowB")
    for p in ((106+40, 117), (107+40, 116), (107+40, 115)):
        ta.dot(*p, "#e8913a")
    for p in ((106+40, 118), (107+40, 118), (108+40, 117)):
        tb.dot(*p, "#e8913a")
    s.css.append(".zz{animation:zz 3s steps(6) infinite}@keyframes zz{0%{transform:translate(0,0);opacity:0}20%{opacity:1}100%{transform:translate(12px,-24px);opacity:0}}")
    z = s.layer(2, cls="zz"); z.text(296, 214, "Z", C["white"])

    # ── robot AGENT-01 ──
    rb = s.layer(4)
    rb.rect(205, 109, 1, 3, C["metalL"])
    rb.rect(198, 112, 16, 10, C["metalL"]); rb.frame(198, 112, 16, 10, C["metal"]); rb.rect(200, 114, 12, 6, C["screen"])
    rb.rect(204, 119, 4, 1, C["cyanD"]); rb.rect(204, 122, 4, 1, C["metalD"])
    rb.rect(199, 123, 14, 10, C["metal"]); rb.frame(199, 123, 14, 10, C["metalD"]); rb.rect(203, 125, 6, 4, C["screen"])
    rb.rect(196, 124, 3, 7, C["metalL"]); rb.rect(198, 133, 16, 4, C["metalDD"])
    for x in (200, 204, 208, 212):
        rb.rect(x, 134, 2, 2, C["metal"])
    rb.dither(196, 137, 20, 1, C["ink"])
    s.css.append(".eyes{animation:eyes 5s steps(1) infinite}@keyframes eyes{0%,93%{opacity:1}94%,97%{opacity:0}}")
    re_ = s.layer(4, cls="eyes"); re_.rect(202, 116, 2, 2, C["cyan"]); re_.rect(208, 116, 2, 2, C["cyan"])
    ant = s.layer(4, cls="blink"); ant.rect(204, 108, 3, 1, C["red"])
    chest = s.layer(4, cls="glow"); chest.rect(204, 126, 4, 2, C["green"])
    arm_a = s.layer(4, cls="slowA"); arm_a.rect(213, 124, 3, 7, C["metalL"])
    arm_b = s.layer(4, cls="slowB"); arm_b.rect(213, 118, 3, 7, C["metalL"]); arm_b.rect(214, 116, 2, 2, C["metalL"])
    s.css.append(".say{animation:say 9s steps(1) infinite}@keyframes say{0%,45%{opacity:1}46%,100%{opacity:0}}"
                 ".say2{animation:say 9s steps(1) infinite;animation-delay:-4.5s}")
    for cls, msg in (("say", "HI! I'M AGENT-01"), ("say2", "TRY: RAG + TOOLS")):
        bub = s.layer(4, cls=cls)
        bw_ = (text_width(msg) + 6) // 2 + 1
        bub.rect(194 - bw_, 120, bw_, 6, C["white"]); bub.rect(193 - bw_, 121, 1, 4, C["white"]); bub.rect(194, 121, 1, 4, C["white"])
        bub.dot(195, 123, C["white"])
        bt = s.layer(2, cls=cls); bt.text((194 - bw_) * 2 + 3, 243, msg, C["ink"])

    # light from the lamp side + vignette
    vg = s.layer(4); vg.dither(0, 146, 240, 4, C["ink"])
    return save("hero/room.svg", s)


# ───────────────────────── intro dialogue ─────────────────────────
def dialogue():
    s = Scene(960, 236, "Intro dialogue")
    sky = s.layer(4); sky.rect(0, 0, 240, 59, C["ink"])
    starfield(s, 240, 59, 30, 21)
    bg = s.layer(4)
    # portrait
    panel(bg, 4, 6, 30, 34, fill="#1b2660")
    bg.dither(7, 9, 24, 28, "#22306e")
    face = s.layer(4); face.sprite(9, 15, FACE, FACE_PAL)
    s.css.append(".eb{animation:eyes 4s steps(1) infinite}@keyframes eyes{0%,93%{opacity:0}94%,97%{opacity:1}}")
    eb = s.layer(4, cls="eb"); eb.rect(12, 23, 3, 2, C["skin"]); eb.rect(21, 23, 3, 2, C["skin"]); eb.rect(12, 24, 3, 1, C["skinD"]); eb.rect(21, 24, 3, 1, C["skinD"])
    panel(bg, 4, 41, 30, 12, fill=C["purpleD"])
    nm = s.layer(2); nm.text(19 + (60 - text_width("MUBASHIR")) // 2 - 6, 91, "MUBASHIR", C["yellow"])
    # text box
    panel(bg, 37, 4, 200, 51)
    lines = []
    for para in CFG["intro"]:
        lines += wrap(para, 250)
    lines = lines[:8]
    t, total = .4, None
    for i, ln in enumerate(lines):
        y = 13 + i * 7 - (1 if len(lines) > 6 else 0)
        tl = s.layer(3); w_ = tl.text(56, y, ln, C["white"] if i else C["yellow"])
        dur = max(.3, len(ln) * .035)
        name = f"dl{i}"
        s.css.append(f".{name}{{transform-box:fill-box;transform-origin:right;transform:scaleX(0);"
                     f"animation:{name} {dur:.2f}s steps({len(ln)}) {t:.2f}s 1 both}}"
                     f"@keyframes {name}{{from{{transform:scaleX(1)}}to{{transform:scaleX(0)}}}}")
        cv = s.layer(3, cls=name); cv.rect(55, y - 1, w_ + 2, 7, C["night"])
        t += dur + .15
    arrow = s.layer(4, cls="blink")
    for k, w_ in enumerate((5, 3, 1)):
        arrow.rect(229 - w_ // 2, 47 + k, w_, 1, C["white"])
    return save("character/intro.svg", s)


# ───────────────────────── section banners ─────────────────────────
def banner(slug, text, sub):
    s = Scene(960, 84, text)
    tw_ = text_width(text)
    # ribbon drawn at unit 4; text at unit 3
    rw = (tw_ * 3) // 4 + 16
    x0 = 120 - rw // 2
    r = s.layer(4)
    r.rect(x0 - 8, 6, 10, 9, C["purpleD"]); r.rect(x0 + rw - 2, 6, 10, 9, C["purpleD"])
    r.dot(x0 - 8, 6, None); r.dot(x0 - 8, 14, None); r.dot(x0 + rw + 7, 6, None); r.dot(x0 + rw + 7, 14, None)
    r.rect(x0 - 1, 13, 3, 2, C["ink"]); r.rect(x0 + rw - 2, 13, 3, 2, C["ink"])
    r.rect(x0, 2, rw, 11, C["ink"]); r.rect(x0 + 1, 3, rw - 2, 9, C["purple"]); r.rect(x0 + 1, 3, rw - 2, 1, C["purpleL"])
    r.rect(x0 + 1, 11, rw - 2, 1, C["purpleD"])
    t = s.layer(3); t.text((x0 * 4 + (rw * 4 - tw_ * 3) // 2) // 3, 7, text, C["white"], shadow=C["purpleD"])
    st = s.layer(2); st.text(240 - text_width(sub) // 2, 34, sub, C["gray"])
    for k, (x, y) in enumerate(((x0 - 16, 4), (x0 + rw + 15, 10), (x0 - 24, 12), (x0 + rw + 23, 3))):
        sp = s.layer(4, cls="twinkle", style=f"animation-delay:-{k * .7:.1f}s")
        sparkle(sp, x, y, [C["yellow"], C["cyanL"], C["pink"], C["white"]][k])
    return save(f"animations/banner-{slug}.svg", s)


# ───────────────────────── inventory ─────────────────────────
def inventory():
    items = CFG["inventory"]
    n = len(items)
    s = Scene(960, 176, "Inventory: tools I use")
    bg = s.layer(4)
    panel(bg, 2, 2, 236, 40)
    slot, gap = 22, 5
    x0 = 120 - (n * slot + (n - 1) * gap) // 2
    s.css.append(f".sel{{animation:sel {n * 1.2}s steps(1) infinite}}@keyframes sel{{0%,{100 / n:.2f}%{{opacity:1}}{100 / n + .01:.2f}%,100%{{opacity:0}}}}")
    for i, it in enumerate(items):
        x = x0 + i * (slot + gap)
        bg.rect(x, 7, slot, slot, C["ink"]); bg.rect(x + 1, 8, slot - 2, slot - 2, "#232858"); bg.rect(x + 1, 8, slot - 2, 1, "#343a7a")
        bg.rect(x + 1, 7 + slot - 2, slot - 2, 1, "#171a3d")
        icon(bg, x + 6, 13, it["icon"])
        sel = s.layer(4, cls="sel", style=f"animation-delay:{i * 1.2 - n * 1.2:.1f}s")
        sel.frame(x - 1, 6, slot + 2, slot + 2, C["yellow"])
        sel.rect(x + slot // 2 - 1, 3, 3, 1, C["yellow"]); sel.dot(x + slot // 2, 4, C["yellow"])
        tl = s.layer(2)
        tl.text((x * 2 + slot) - text_width(it["name"]) // 2, 62, it["name"], C["white"])
    return save("icons/inventory.svg", s)


# ───────────────────────── project cartridges ─────────────────────────
def cartridge(i, feat):
    r = REPOS.get(feat["repo"])
    if not r:
        return None
    lang = r.get("language") or "Code"
    band = lang_color(lang)
    s = Scene(480, 256, f"{feat['title']} - {r.get('description') or ''}")
    sh = s.layer(4)
    sh.rect(3, 2, 114, 60, C["ink"]); sh.rect(2, 3, 116, 58, C["ink"])
    sh.rect(3, 3, 114, 58, "#3a3d5c"); sh.rect(3, 3, 114, 1, "#5a5f88"); sh.rect(3, 3, 1, 58, "#4b4f74")
    sh.rect(3, 60, 114, 1, "#24263d"); sh.rect(116, 3, 1, 58, "#24263d")
    for k in range(4):
        sh.rect(34, 53 + k * 2, 52, 1, "#2a2c45")
    sh.rect(8, 6, 104, 44, C["ink"]); sh.rect(9, 7, 102, 42, "#141633")
    sh.rect(9, 7, 102, 16, band); sh.rect(9, 22, 102, 1, shade(band, .6)); sh.rect(9, 7, 102, 1, shade(band, 1.35))
    sh.rect(11, 9, 12, 12, shade(band, .55)); icon(sh, 12, 10, feat["icon"])
    tc = C["ink"] if lum(band) > .55 else C["white"]
    tl = s.layer(3); tl.text(36, 12, fit(feat["title"], 108), tc, shadow=None)
    sub = s.layer(2); sub.text(54, 37, fit(f"MUBASHIRYAQOOB/{r['name']}", 160), shade(tc, .8) if tc == C["white"] else shade(band, .35))
    desc = wrap(r.get("description") or "No description yet.", 196)
    dl = s.layer(2)
    for k, ln in enumerate(desc[:3]):
        dl.text(22, 52 + k * 8, ln, "#d7d5f5")
    meta = s.layer(2)
    meta.rect(22, 82, 5, 5, band); x = 30 + meta.text(30, 82, lang, C["gray"]) + 8
    ic = s.layer(1)
    for nm, val in (("star", r["stars"]), ("fork", r["forks"])):
        ic.sprite(x * 2, 163, ICONS[nm][0], ICONS[nm][1])  # 10px icons at unit 1
        x += 7
        x += meta.text(x, 82, str(val), C["gray"]) + 8
    upd = "UPDATED " + r["pushed_at"][:10]
    meta.text(220 - text_width(upd), 82, upd, C["grayD"])
    if r.get("homepage"):
        live = s.layer(2, cls="blink"); live.text(20, 108, "* LIVE DEMO", C["green"])
    st = s.layer(2, cls="blink"); st.text(218 - text_width("> OPEN REPO"), 108, "> OPEN REPO", C["yellow"])
    s.clip_rect("lab", 36, 28, 408, 168)
    s.css.append(".shine{animation:shine 6s steps(30) infinite}@keyframes shine{0%{transform:translateX(-120px)}60%,100%{transform:translateX(520px)}}")
    sn = s.layer(4, cls="shine", clip="lab")
    for k in range(42):
        sn.rect(k // 2 + 0, 6 + k, 4, 1, "#ffffff@0.10")
    return save(f"room/cartridge-{i + 1}.svg", s)


# ───────────────────────── player status (stats) ─────────────────────────
def status():
    cs = calendar_stats()
    s = Scene(960, 236, "Player status: real GitHub stats")
    bg = s.layer(4)
    panel(bg, 2, 2, 236, 55)
    panel(bg, 7, 7, 28, 30, fill="#1b2660")
    face = s.layer(4); face.sprite(11, 12, FACE, FACE_PAL)
    tl = s.layer(3)
    tl.text(52, 13, D["name"].upper(), C["yellow"])
    joined = dt.date.fromisoformat(D["created_at"][:10]).strftime("%b %Y").upper()
    rows = [("CLASS", CFG["roles"][0]), ("GUILD", CFG.get("school")), ("BASE", D.get("location")), ("JOINED", joined)]
    y = 22
    for k_, v_ in rows:
        if v_:
            tl.text(52, y, fit(f"{k_:<7}{v_}", 108), C["white"]); y += 7
    if cs:
        tl.text(52, 51, f"ACTIVE DAYS {cs['active']}/{cs['span']}", C["cyanL"])
        bx, by, bw = 14, 47, 100
        bar = s.layer(4)
        bar.rect(bx, by, bw + 2, 5, C["ink"]); bar.rect(bx + 1, by + 1, bw, 3, "#232858")
        fill = max(1, round(bw * cs["active"] / cs["span"]))
        bar.rect(bx + 1, by + 1, fill, 3, C["green"]); bar.rect(bx + 1, by + 1, fill, 1, "#a8ffc8")
        shine = s.layer(4, cls="blink"); shine.dot(bx + fill, by + 2, C["white"])
    stats = [("chest", D.get("public_repos"), "PUBLIC REPOS"), ("star", sum(r["stars"] for r in D["repos"]), "STARS"),
             ("fork", sum(r["forks"] for r in D["repos"]), "FORKS"), ("heart", D.get("followers"), "FOLLOWERS"),
             ("sprout", cs["total"] if cs else None, "CONTRIBS (1Y)"), ("flame", cs["longest"] if cs else None, "BEST STREAK")]
    for k, (ic, val, label) in enumerate(stats):
        col, row = k % 3, k // 3
        x, y = 124 + col * 37, 8 + row * 24
        bg.rect(x, y, 35, 21, C["ink"]); bg.rect(x + 1, y + 1, 33, 19, "#1b1f4a"); bg.rect(x + 1, y + 1, 33, 1, "#2a3070")
        lyr = s.layer(4, cls="float" if ic in ("heart", "star") else None, style=f"animation-delay:-{k * .5}s")
        icon(lyr, x + 3, y + 3, ic)
        v = "N/A" if val is None else str(val) + (" D" if ic == "flame" else "")
        nt = s.layer(3); nt.text(((x + 15) * 4) // 3, ((y + 5) * 4) // 3, v, C["white"])
        lt = s.layer(2); lt.text((x + 3) * 2, (y + 15) * 2, label, C["gray"])
    return save("stats/status.svg", s)


# ───────────────────────── contribution farm ─────────────────────────
def farm():
    cal = D.get("calendar")
    cs = calendar_stats()
    night, wk = is_night(), weather_kind()
    s = Scene(960, 296, "Contribution farm: each crop is a day of GitHub contributions")
    bg = s.layer(4)
    skyc = ["#090d28", "#0f1542"] if night else ["#4f9cf0", "#73b4f5"]
    bg.rect(0, 0, 240, 18, skyc[0]); bg.rect(0, 10, 240, 8, skyc[1]); bg.dither(0, 9, 240, 2, skyc[1])
    if night:
        starfield(s, 240, 14, 24, 31)
        bg.disc(222, 6, 3, "#f4e9c1")
    else:
        bg.disc(222, 6, 3, "#ffe066")
    s.css.append(".drift1{animation:drift 60s steps(240) infinite}@keyframes drift{from{transform:translateX(-200px)}to{transform:translateX(1000px)}}")
    cl = s.layer(4, cls="drift1")
    for k in range(3):
        cl.disc(20 + k * 80, 8 + (k % 2) * 3, 6, "#2a3166" if night else "#f4f7ff", ry=2)
    # hills + field
    bg.rect(0, 18, 240, 56, "#1d4a30")
    for x in range(0, 240):
        h = int(3 + 2 * math.sin(x / 9) + math.sin(x / 4))
        bg.rect(x, 18 - h + 3, 1, h, "#1d4a30" if x % 2 else "#205236")
    bg.dither(0, 20, 240, 2, "#2a6a44")
    title = "CONTRIBUTION FARM"
    tt = s.layer(3)
    if cs:
        title += f" - {cs['total']} CONTRIBUTIONS IN THE LAST YEAR"
    tt.text(160 - text_width(title) // 2, 4, title, C["white"], shadow=C["ink"])
    x0, y0 = 22, 28
    if cal:
        days = cal["days"][-371:]
        first = dt.date.fromisoformat(days[0][0])
        mx = max([c for _, c in days] + [1])
        field = s.layer(4)
        crops = s.layer(4)
        bloom = s.layer(4, cls="twinkle")
        months = s.layer(2)
        last_m = None
        for idx, (ds, c) in enumerate(days):
            d = dt.date.fromisoformat(ds)
            col = ((d - first).days + (first.weekday() + 1) % 7) // 7
            row = (d.weekday() + 1) % 7
            x, y = x0 + col * 4, y0 + row * 4
            field.rect(x, y, 3, 3, "#3a271e" if c == 0 else "#4a3226")
            field.dot(x, y + 2, "#2e1f18")
            if c:
                lvl = min(4, 1 + int(3.999 * (c / mx) ** .6)) if mx > 1 else 1
                crops.dot(x + 1, y + 1, C["green"])
                if lvl >= 2:
                    crops.dot(x, y, C["greenM"]); crops.dot(x + 2, y, C["greenM"])
                if lvl >= 3:
                    crops.dot(x + 1, y, C["greenD"]); crops.dot(x + 1, y - 1, C["green"])
                if lvl >= 4:
                    bloom.dot(x + 1, y - 1, C["pink"])
            if d.day <= 7 and row == 0 and d.strftime("%b") != last_m:
                last_m = d.strftime("%b")
                months.text(x * 2, (y0 - 4) * 2, last_m.upper(), "#cfe8d6")
        dl = s.layer(2)
        for lbl, row in (("MON", 1), ("WED", 3), ("FRI", 5)):
            dl.text((x0 - 2) * 2 - text_width(lbl) - 2, (y0 + row * 4) * 2 + 1, lbl, "#9cc9ab")
    else:
        t = s.layer(3); t.text(120, 50, "CONTRIBUTION DATA UNAVAILABLE", C["gray"])
    # fence + path
    fn = s.layer(4)
    fn.rect(0, 59, 240, 1, C["woodL"]); fn.rect(0, 62, 240, 1, C["wood"])
    for x in range(2, 240, 8):
        fn.rect(x, 57, 2, 7, C["wood"]); fn.dot(x, 57, C["woodL"])
    fn.rect(0, 64, 240, 10, "#6b4a35"); fn.dither(0, 64, 240, 10, "#5e4130")
    if wk == "rain":
        s.css.append(".rain{animation:rain .5s steps(4) infinite}@keyframes rain{from{transform:translate(0,-32px)}to{transform:translate(-8px,32px)}}")
        rnd = random.Random(4)
        for k in range(2):
            rl = s.layer(4, cls="rain", style=f"animation-delay:-{k * .25}s")
            for _ in range(60):
                x, y = rnd.randrange(244), rnd.randrange(-8, 74)
                rl.dot(x, y, "#9fbfff@0.55"); rl.dot(x - 1, y + 1, "#9fbfff@0.3")
    walker(s, 51, dur=30)
    # legend + footnote
    lg = s.layer(4)
    lx = 196
    for k in range(5):
        x = lx + k * 5
        lg.rect(x, 68, 3, 3, "#3a271e" if k == 0 else "#4a3226")
        if k >= 1: lg.dot(x + 1, 69, C["green"])
        if k >= 2: lg.dot(x, 68, C["greenM"]); lg.dot(x + 2, 68, C["greenM"])
        if k >= 3: lg.dot(x + 1, 67, C["green"])
        if k >= 4: lg.dot(x + 1, 66, C["pink"])
    lt = s.layer(2)
    lt.text(lx * 2 - 22, 137, "LESS", "#e8d5c4"); lt.text((lx + 25) * 2 + 2, 137, "MORE", "#e8d5c4")
    if cs:
        lt.text(8, 137, f"BEST STREAK {cs['longest']} DAYS - {cs['active']} ACTIVE DAYS", "#e8d5c4")
    return save("stats/farm.svg", s)


# ───────────────────────── language library ─────────────────────────
def library():
    langs = sorted(D["languages"].items(), key=lambda kv: -kv[1])
    total = sum(v for _, v in langs) or 1
    main = [(n, v) for n, v in langs if v / total >= .006]
    other = total - sum(v for _, v in main)
    if other > 0:
        main.append(("Other", other))
    s = Scene(960, 304, "Language library: real share of code by bytes")
    bg = s.layer(4)
    bg.rect(0, 0, 240, 76, "#14163a"); bg.dither(0, 0, 240, 76, "#171a42")
    for x in range(0, 240, 30):
        bg.rect(x, 0, 1, 52, "#191c46")
    bg.rect(2, 52, 236, 3, C["woodL"]); bg.rect(2, 53, 236, 2, C["wood"]); bg.rect(2, 55, 236, 1, C["woodDD"])
    bg.rect(4, 56, 2, 4, C["woodD"]); bg.rect(234, 56, 2, 4, C["woodD"])
    rnd = random.Random(9)
    counts = [max(1, round(v / total * 30)) for _, v in main]
    bw = 6
    width = sum(counts) * bw + (len(main) - 1) * 3
    while width > 210:
        k = counts.index(max(counts)); counts[k] -= 1
        width = sum(counts) * bw + (len(main) - 1) * 3
    x = 120 - width // 2
    labels = s.layer(2)
    for gi, ((name, v), n) in enumerate(zip(main, counts)):
        col = lang_color(name) if name != "Other" else C["grayD"]
        disp = {"PLpgSQL": "PL/PGSQL", "Other": "OTHER"}.get(name, name)
        for b in range(n):
            h = max(len(norm(disp)) * 3 + 6, 30) if b == 0 else rnd.randint(26, 34)
            lyr = s.layer(4, cls="peek" if gi == 0 and b == 0 else None)
            lyr.rect(x, 52 - h, bw, h, col)
            lyr.rect(x, 52 - h, 1, h, shade(col, 1.3)); lyr.rect(x + bw - 1, 52 - h, 1, h, shade(col, .6))
            lyr.rect(x, 52 - h + 2, bw, 1, shade(col, .6)); lyr.rect(x, 52 - 3, bw, 1, shade(col, .6))
            if b == 0:
                tl = s.layer(2, cls="peek" if gi == 0 else None)
                tl.vtext(x * 2 + 4 + 1, (52 - h + 4) * 2, disp, C["ink"] if lum(col) > .5 else C["white"])
            x += bw
        x += 3
    s.css.append(".peek{animation:peek 6s steps(1) infinite}@keyframes peek{0%,70%{transform:translateY(0)}72%,90%{transform:translateY(-12px)}}")
    # candle
    cd = s.layer(4)
    cd.rect(228, 44, 3, 8, "#f3e6d0"); cd.rect(227, 51, 5, 1, C["metalL"])
    fa = s.layer(4, cls="frameA"); fa.rect(229, 41, 1, 3, C["orange"]); fa.dot(229, 41, C["yellow"])
    fb = s.layer(4, cls="frameB"); fb.rect(229, 42, 1, 2, C["orange"]); fb.dot(230, 41, C["yellow"])
    # legend
    lg = s.layer(2)
    sq = s.layer(2)
    for k, (name, v) in enumerate(main):
        cx, cy = 14 + (k % 5) * 92, 122 + (k // 5) * 10
        disp = {"PLpgSQL": "PL/PGSQL"}.get(name, name)
        sq.rect(cx, cy, 5, 5, lang_color(name) if name != "Other" else C["grayD"])
        lg.text(cx + 8, cy, f"{disp} {v / total * 100:.1f}%", C["white"])
    n_repos = len(D["repos"])
    lg.text(14, 144, f"SHARE OF BYTES ACROSS {n_repos} PUBLIC REPOS - SOURCE: GITHUB LANGUAGES API", C["grayD"])
    return save("room/library.svg", s)


# ───────────────────────── interests skill-tree ─────────────────────────
def interests():
    items = CFG["interests"]
    s = Scene(960, 216, "Currently exploring")
    bg = s.layer(4)
    panel(bg, 2, 2, 236, 50)
    cols = math.ceil(len(items) / 2)
    nodes = [("CURIOSITY", 20, 27)]
    for i, it in enumerate(items):
        nodes.append((it, 52 + (i // 2) * ((200 - 52) // max(1, cols - 1)), 15 if i % 2 == 0 else 38))
    ed = s.layer(4)
    edges = [(0, 1), (0, 2)] + [(i, i + 2) for i in range(1, len(nodes) - 2)] + [(i, i + 1) for i in range(1, len(nodes) - 1, 2)]
    for a, b in edges:
        if b < len(nodes):
            ed.line(nodes[a][1], nodes[a][2], nodes[b][1], nodes[b][2], "#3a3270")
    s.css.append(".pulse{animation:glow 2.6s ease-in-out infinite}")
    lt = s.layer(2)
    for k, (name, x, y) in enumerate(nodes):
        g = s.layer(4, cls="pulse", style=f"animation-delay:{k * .25 - 3:.2f}s")
        c = C["yellow"] if k == 0 else [C["cyan"], C["pink"], C["purpleL"], C["green"]][k % 4]
        g.rect(x - 2, y - 1, 5, 3, c); g.rect(x - 1, y - 2, 3, 5, c); g.dot(x, y, C["white"])
        g.rect(x - 3, y, 7, 1, c + "@0.35"); g.rect(x, y - 3, 1, 7, c + "@0.35")
        lt.text(x * 2 - text_width(name) // 2, (y + 4) * 2, name, C["white"])
    s.css.append(".orb{animation:orb 5s steps(50) infinite}@keyframes orb{from{transform:translateX(0)}to{transform:translateX(760px)}}")
    ob = s.layer(4, cls="orb"); sparkle(ob, 22, 27, C["yellow"])
    hint = s.layer(2); hint.text(464 - text_width("INTERESTS, NOT RANKINGS"), 88, "INTERESTS, NOT RANKINGS", C["grayD"])
    return save("animations/interests.svg", s)


# ───────────────────────── contact (save point + warp buttons) ─────────────────────────
def save_point():
    s = Scene(960, 120, "Save point")
    bg = s.layer(4)
    panel(bg, 2, 2, 236, 26)
    cr = s.layer(4, cls="float")
    for k, w_ in enumerate((1, 3, 5, 7, 5, 3, 1)):
        cr.rect(20 - w_ // 2, 7 + k * 2, w_, 2, [C["cyanL"], C["cyan"], C["cyan"], C["cyanD"], C["cyanD"], C["purple"], C["purpleD"]][k])
    cr.dot(19, 10, C["white"])
    gl = s.layer(4, cls="glow"); gl.disc(20, 14, 8, "#3ee6ff@0.12")
    for k, (x, y) in enumerate(((12, 8), (29, 20), (28, 7))):
        sp = s.layer(4, cls="twinkle", style=f"animation-delay:-{k}s"); sparkle(sp, x, y, C["yellow"])
    t = s.layer(3); t.text(48, 11, "SAVE POINT REACHED!", C["yellow"])
    t2 = s.layer(2); t2.text(72, 34, "WANT TO TEAM UP, CHAT ABOUT AI, OR OFFER AN INTERNSHIP? PICK A WARP BELOW.", C["white"])
    save("icons/save-point.svg", s)
    out = []
    for ln in CFG["links"]:
        if not ln.get("url"):
            continue
        b = Scene(240, 60, ln["label"])
        l = b.layer(4)
        l.rect(1, 1, 58, 13, C["ink"]); l.rect(0, 2, 60, 11, C["ink"])
        l.rect(1, 2, 58, 11, C["purpleD"]); l.rect(1, 2, 58, 1, C["purple"]); l.rect(1, 12, 58, 1, "#3d2670")
        icon(l, 3, 3, ln["icon"])
        tl = b.layer(3); tl.text(20, 8, ln["label"], C["white"])
        ar = b.layer(3, cls="blink"); ar.text(72, 8, ">", C["yellow"])
        out.append((save(f"icons/link-{ln['label'].lower()}.svg", b), ln))
    return out


def footer():
    s = Scene(960, 112, "Footer")
    bg = s.layer(4)
    bg.rect(0, 0, 240, 28, C["ink"])
    starfield(s, 240, 16, 18, 41)
    bg.rect(0, 20, 240, 8, "#1d4a30"); bg.dither(0, 20, 240, 1, "#2a6a44")
    for x in range(3, 240, 11):
        bg.dot(x, 19, C["greenM"]); bg.dot(x + 1, 18, C["green"])
    walker(s, 8, dur=22, delay=6)
    t = s.layer(2)
    msg = "THANKS FOR VISITING! THIS ROOM AUTO-SAVES EVERY 6 HOURS VIA GITHUB ACTIONS"
    t.text(240 - text_width(msg) // 2, 6, msg, C["white"])
    when = "LAST SAVE " + D["fetched_at"].replace("T", " ").replace("+00:00", " UTC")
    t.text(240 - text_width(when) // 2, 15, when, C["grayD"])
    return save("animations/footer.svg", s)


def main():
    out = {"room": room(), "intro": dialogue(), "inventory": inventory(), "status": status(), "farm": farm(),
           "library": library(), "interests": interests(), "footer": footer()}
    for slug, text, sub in (("intro", "PLAYER 1", "A QUICK HELLO"), ("gear", "INVENTORY", "TOOLS I BUILD WITH"),
                            ("quests", "QUEST LOG", "PROJECTS I'VE SHIPPED - CLICK A CARTRIDGE"),
                            ("status", "PLAYER STATUS", "LIVE FROM THE GITHUB API"),
                            ("farm", "THE FARM", "EVERY CROP IS A DAY OF CONTRIBUTIONS"),
                            ("library", "LIBRARY", "LANGUAGES, SIZED BY REAL CODE"),
                            ("lab", "AI LAB", "WHAT I'M EXPLORING RIGHT NOW"), ("contact", "SAVE POINT", "SAY HELLO")):
        out[f"banner-{slug}"] = banner(slug, text, sub)
    out["cartridges"] = [(c, f) for i, f in enumerate(CFG["featured"]) if (c := cartridge(i, f))]
    out["links"] = save_point()
    json.dump({k: v for k, v in out.items()}, open(os.path.join(ROOT, "data", "assets.json"), "w"), indent=1, default=str)
    sizes = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(A) for f in fs)
    print(f"assets rendered ({sizes / 1024:.0f} KB total)")


if __name__ == "__main__":
    main()
