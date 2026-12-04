#!/usr/bin/env python3
"""Renders the "Minimal Glass" profile SVGs into ../assets from live GitHub data.

Run:  GITHUB_TOKEN=xxx python3 scripts/build.py
Edit PROFILE / PROJECTS / STACK below to change the content.
"""
import base64
import datetime as dt
import html
import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "MubashirYaqoob")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets")

# ───────────────────────── content ─────────────────────────
PROFILE = {
    "name": "Mubashir Yaqoob",
    "subtitle": "AI Engineer  ·  Full-stack builder  ·  Final-year CS @ FAST-NUCES",
    "rotating": ["RAG systems", "3D generators", "AI marketplaces", "full-stack apps"],
    "pills": ["Python", "FastAPI", "Next.js", "PyTorch"],
    "status": "Open to internships",
}
NOW = [
    ("NOW BUILDING", "GEN3D", "Image → textured 3D mesh"),
    ("EXPLORING", "Agents & RAG", "LLM apps that ship"),
    ("LOOKING FOR", "Internships", "SWE · AI / ML roles"),
]
PROJECTS = [  # (repo, title, kicker, description, tags, gradient)
    ("FYP", "GEN3D", "Final Year Project",
     "Single image → textured 3D mesh with a trained generator and learned mesh simplification.",
     ["PyTorch", "3D Vision"], ("#8B5CF6", "#3B82F6")),
    ("Real-Time-Assistant", "DocMind", "RAG",
     "Chat with any PDF — grounded answers with page citations and conversation memory.",
     ["RAG", "FastAPI", "LLMs"], ("#22D3EE", "#3B82F6")),
    ("AI-TUTOR", "AI Tutor", "Marketplace",
     "Tutor matching & booking marketplace for Islamabad, Rawalpindi and Peshawar.",
     ["Next.js", "Matching"], ("#F472B6", "#8B5CF6")),
    ("VISA-SCH", "VisaShield", "Gemini",
     "Fraud checker for overseas job documents, with verdicts explained in Roman-Urdu.",
     ["Gemini", "Safety"], ("#34D399", "#22D3EE")),
    ("KHUBE", "KHUBE", "E-commerce",
     "Full-stack online store with an admin panel, built on Next.js and Supabase.",
     ["Next.js", "Supabase"], ("#FB923C", "#F472B6")),
    ("Youtube-Vedio-Summarization-by-using-groq-gemini-ollama-", "TubeNotes", "Summarizer",
     "YouTube → structured notes, timestamps and a RAG chat. Groq, Gemini or Ollama.",
     ["Groq", "Ollama", "RAG"], ("#FACC15", "#FB923C")),
]
STACK = [
    ("AI / ML", [("Python", "python"), ("PyTorch", "pytorch"), ("Hugging Face", "huggingface"),
                 ("LangChain", "langchain"), ("Gemini", "googlegemini"), ("Ollama", "ollama")]),
    ("Backend", [("FastAPI", "fastapi"), ("Supabase", "supabase"), ("PostgreSQL", "postgresql"),
                 ("Docker", "docker"), ("Linux", "linux")]),
    ("Frontend", [("Next.js", "nextdotjs"), ("React", "react"), ("TypeScript", "typescript"),
                  ("Tailwind", "tailwindcss"), ("Flutter", "flutter"), ("Dart", "dart")]),
]

# ───────────────────────── style ─────────────────────────
FONT = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Segoe UI', Inter, 'Helvetica Neue', Arial, sans-serif"
MONO = "'SF Mono', 'JetBrains Mono', Menlo, Consolas, monospace"
W = 1000
BLOBS = ["#7C3AED", "#2563EB", "#DB2777", "#0891B2"]
esc = html.escape


def tw(text, size, k=0.56):
    """Rough text width estimate for the system UI font."""
    return len(text) * size * k


# ───────────────────────── data ─────────────────────────
def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers=headers or {})
    req.add_header("User-Agent", "profile-builder")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(), r.headers.get("Content-Type", "")


def gql(query, **variables):
    body = json.dumps({"query": query, "variables": variables}).encode()
    raw, _ = http("https://api.github.com/graphql", body,
                  {"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
    out = json.loads(raw)
    if "errors" in out:
        raise SystemExit(out["errors"])
    return out["data"]


def fetch():
    q = """query($login:String!){ user(login:$login){
      avatarUrl(size:280) followers{totalCount}
      repositories(first:100, ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false){
        totalCount nodes{ name stargazerCount primaryLanguage{ name color } } }
      contributionsCollection{ contributionCalendar{ totalContributions
        weeks{ contributionDays{ contributionCount date } } } } } }"""
    u = gql(q, login=USER)["user"]
    raw, ctype = http(u["avatarUrl"])
    u["avatar"] = f"data:{ctype or 'image/png'};base64,{base64.b64encode(raw).decode()}"
    u["repos"] = {r["name"]: r for r in u["repositories"]["nodes"]}
    return u


def icon_path(slug):
    try:
        raw, _ = http(f"https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{slug}.svg")
        m = re.search(r'\sd="([^"]+)"', raw.decode())
        return m.group(1) if m else None
    except Exception:
        return None


def streaks(days):
    longest = cur = 0
    for d in days:
        cur = cur + 1 if d["contributionCount"] else 0
        longest = max(longest, cur)
    # current streak: allow today to be empty
    current, seq = 0, list(reversed(days))
    if seq and not seq[0]["contributionCount"]:
        seq = seq[1:]
    for d in seq:
        if not d["contributionCount"]:
            break
        current += 1
    return current, longest


# ───────────────────────── svg kit ─────────────────────────
BASE_CSS = f"""
text{{font-family:{FONT};}}
.mono{{font-family:{MONO};}}
.blob{{transform-box:fill-box;transform-origin:center;}}
.b0{{animation:d0 16s ease-in-out infinite}} .b1{{animation:d1 19s ease-in-out infinite}}
.b2{{animation:d2 22s ease-in-out infinite}} .b3{{animation:d3 18s ease-in-out infinite}}
@keyframes d0{{0%,100%{{transform:translate(0,0) scale(1)}}50%{{transform:translate(90px,40px) scale(1.2)}}}}
@keyframes d1{{0%,100%{{transform:translate(0,0) scale(1.1)}}50%{{transform:translate(-80px,30px) scale(.9)}}}}
@keyframes d2{{0%,100%{{transform:translate(0,0) scale(.9)}}50%{{transform:translate(60px,-40px) scale(1.15)}}}}
@keyframes d3{{0%,100%{{transform:translate(0,0)}}50%{{transform:translate(-70px,-30px)}}}}
.up{{animation:up 1s cubic-bezier(.2,.7,.2,1) both}}
@keyframes up{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
.shine{{animation:shine 7s ease-in-out infinite}}
@keyframes shine{{0%{{transform:translateX(-60%)}}55%,100%{{transform:translateX(160%)}}}}
"""


class Svg:
    def __init__(self, w, h, blobs=True, bg=True, seed=0):
        self.w, self.h, self.bg, self.blobs, self.seed = w, h, bg, blobs, seed
        self.defs, self.css, self.body, self.n = [], [BASE_CSS], [], 0

    def uid(self, p):
        self.n += 1
        return f"{p}{self.n}"

    def glass(self, x, y, w, h, r=20, delay=0.0, shine=True):
        cid = self.uid("c")
        self.defs.append(f'<clipPath id="{cid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>')
        s = (f'<g class="up" style="animation-delay:{delay:.2f}s">'
             f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="url(#glass)"/>')
        if shine:
            s += (f'<g clip-path="url(#{cid})"><rect class="shine" style="animation-delay:{delay + 1:.2f}s" '
                  f'x="{x}" y="{y}" width="{w * 0.6:.0f}" height="{h}" fill="url(#shineG)"/></g>')
        s += (f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" '
              f'stroke="url(#edge)" stroke-width="1"/></g>')
        self.body.append(s)

    def add(self, s):
        self.body.append(s)

    def render(self):
        w, h = self.w, self.h
        defs = f"""
<linearGradient id="bgG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#11111C"/><stop offset="1" stop-color="#08080E"/></linearGradient>
<filter id="blur" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="55"/></filter>
<linearGradient id="glass" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".11"/><stop offset="1" stop-color="#fff" stop-opacity=".04"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2=".4" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".38"/><stop offset=".5" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity=".16"/></linearGradient>
<linearGradient id="shineG" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".07"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<linearGradient id="ink" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFFFFF"/><stop offset="1" stop-color="#C4B5FD"/></linearGradient>
<linearGradient id="accent" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#A78BFA"/><stop offset=".5" stop-color="#60A5FA"/><stop offset="1" stop-color="#F472B6"/></linearGradient>
<clipPath id="frame"><rect width="{w}" height="{h}" rx="28"/></clipPath>"""
        parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">',
                 f"<defs>{defs}{''.join(self.defs)}</defs>",
                 f"<style>{''.join(self.css)}</style>",
                 '<g clip-path="url(#frame)">']
        if self.bg:
            parts.append(f'<rect width="{w}" height="{h}" fill="url(#bgG)"/>')
        if self.blobs:
            spots = [(0.12, 0.25), (0.85, 0.2), (0.6, 0.95), (0.3, 0.9)]
            r = max(90, min(h * 0.55, 220))
            parts.append('<g filter="url(#blur)" opacity=".55">')
            for i, (fx, fy) in enumerate(spots):
                c = BLOBS[(i + self.seed) % 4]
                parts.append(f'<circle class="blob b{i}" cx="{w * fx:.0f}" cy="{h * fy:.0f}" r="{r:.0f}" fill="{c}"/>')
            parts.append("</g>")
        parts += self.body
        parts.append("</g>")
        if self.bg:
            parts.append(f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="28" stroke="#fff" stroke-opacity=".07"/>')
        parts.append("</svg>")
        return "\n".join(parts)


def pill(x, y, text, size=13, h=30, strong=False):
    w = tw(text, size) + 28
    fill = ".14" if strong else ".07"
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="{h / 2}" fill="#fff" fill-opacity="{fill}" '
            f'stroke="#fff" stroke-opacity=".14"/><text x="{x + w / 2:.0f}" y="{y + h / 2 + size * .36:.1f}" '
            f'font-size="{size}" font-weight="500" fill="#fff" fill-opacity=".85" text-anchor="middle">{esc(text)}</text>'), w


def wrap(text, n):
    lines, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > n and cur:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur]


# ───────────────────────── sections ─────────────────────────
def hero(u):
    s = Svg(W, 330)
    s.css.append("""
.ring{transform-box:fill-box;transform-origin:center;animation:spin 10s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
.pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2s ease-out infinite}
@keyframes pulse{0%{transform:scale(1);opacity:.7}100%{transform:scale(3.2);opacity:0}}
.w{opacity:0;animation:word 12s ease-in-out infinite both}
@keyframes word{0%{opacity:0;transform:translateY(10px)}4%,21%{opacity:1;transform:none}25%,100%{opacity:0;transform:translateY(-10px)}}
""")
    s.defs.append('<linearGradient id="ringG" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#A78BFA"/>'
                  '<stop offset=".5" stop-color="#22D3EE"/><stop offset="1" stop-color="#F472B6"/></linearGradient>'
                  '<clipPath id="av"><circle cx="160" cy="165" r="70"/></clipPath>')
    s.glass(36, 36, W - 72, 258, r=26)
    # avatar
    s.add('<g class="up" style="animation-delay:.15s">'
          '<circle class="ring" cx="160" cy="165" r="80" stroke="url(#ringG)" stroke-width="2.5" '
          'stroke-dasharray="120 26 40 26" stroke-linecap="round"/>'
          f'<image href="{u["avatar"]}" x="90" y="95" width="140" height="140" clip-path="url(#av)" '
          'preserveAspectRatio="xMidYMid slice"/>'
          '<circle cx="160" cy="165" r="70" stroke="#fff" stroke-opacity=".25"/></g>')
    x = 280
    s.add(f'<g class="up" style="animation-delay:.25s"><text x="{x}" y="128" font-size="50" font-weight="700" '
          f'letter-spacing="-1.6" fill="url(#ink)">{esc(PROFILE["name"])}</text></g>')
    s.add(f'<g class="up" style="animation-delay:.35s"><text x="{x + 2}" y="162" font-size="16.5" fill="#fff" '
          f'fill-opacity=".6" letter-spacing=".2">{esc(PROFILE["subtitle"])}</text></g>')
    lead = "I build"
    s.add(f'<g class="up" style="animation-delay:.45s"><text x="{x + 2}" y="203" font-size="21" font-weight="500" '
          f'fill="#fff" fill-opacity=".9">{lead}</text></g>')
    wx = x + 2 + tw(lead, 21, .5) + 8
    n = len(PROFILE["rotating"])
    for i, word in enumerate(PROFILE["rotating"]):
        s.add(f'<text class="w" style="animation-delay:{i * 12 / n:.1f}s;animation-duration:12s" x="{wx:.0f}" y="203" '
              f'font-size="21" font-weight="600" fill="url(#accent)">{esc(word)}</text>')
    px = x + 2
    g = ['<g class="up" style="animation-delay:.55s">']
    for p in PROFILE["pills"]:
        el, pw = pill(px, 228, p)
        g.append(el)
        px += pw + 10
    g.append("</g>")
    s.add("".join(g))
    # status chip
    st = PROFILE["status"]
    cw = tw(st, 13) + 46
    cx = W - 36 - 26 - cw
    s.add(f'<g class="up" style="animation-delay:.7s"><rect x="{cx:.0f}" y="62" width="{cw:.0f}" height="30" rx="15" '
          f'fill="#10B981" fill-opacity=".12" stroke="#34D399" stroke-opacity=".35"/>'
          f'<circle class="pulse" cx="{cx + 18:.0f}" cy="77" r="4" fill="#34D399"/>'
          f'<circle cx="{cx + 18:.0f}" cy="77" r="4" fill="#34D399"/>'
          f'<text x="{cx + 30:.0f}" y="81.5" font-size="13" font-weight="500" fill="#A7F3D0">{esc(st)}</text></g>')
    return s.render()


def now():
    s = Svg(W, 170, seed=1)
    gap, pad = 18, 36
    cw = (W - pad * 2 - gap * 2) / 3
    for i, (label, title, sub) in enumerate(NOW):
        x = pad + i * (cw + gap)
        d = .1 + i * .12
        s.glass(x, 30, cw, 110, r=22, delay=d)
        s.add(f'<g class="up" style="animation-delay:{d + .1:.2f}s">'
              f'<text x="{x + 24:.0f}" y="64" class="mono" font-size="11" letter-spacing="2" fill="#fff" fill-opacity=".45">{label}</text>'
              f'<text x="{x + 24:.0f}" y="98" font-size="25" font-weight="650" letter-spacing="-.6" fill="url(#ink)">{esc(title)}</text>'
              f'<text x="{x + 24:.0f}" y="122" font-size="14" fill="#fff" fill-opacity=".55">{esc(sub)}</text></g>')
    return s.render()


def heading(text, sub):
    s = Svg(W, 64, blobs=False, bg=False)
    s.add(f'<text x="{W / 2}" y="30" text-anchor="middle" font-size="22" font-weight="650" letter-spacing="-.4" '
          f'fill="#8B8BA3">{esc(text)}</text>'
          f'<text x="{W / 2}" y="52" text-anchor="middle" class="mono" font-size="11" letter-spacing="2.5" '
          f'fill="#8B8BA3" fill-opacity=".7">{esc(sub.upper())}</text>')
    return s.render()


def project(p, u, idx):
    repo, title, kicker, desc, tags, (c1, c2) = p
    info = u["repos"].get(repo, {})
    w, h = 490, 200
    s = Svg(w, h, seed=idx)
    gid = s.uid("g")
    s.defs.append(f'<linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
                  f'<stop offset="1" stop-color="{c2}"/></linearGradient>')
    s.glass(14, 14, w - 28, h - 28, r=22)
    mono = "".join(wd[0] for wd in title.replace("-", " ").split())[:2].upper() if " " in title else title[:2].upper()
    s.add(f'<g class="up" style="animation-delay:.1s">'
          f'<rect x="38" y="38" width="46" height="46" rx="14" fill="url(#{gid})"/>'
          f'<rect x="38.5" y="38.5" width="45" height="45" rx="14" stroke="#fff" stroke-opacity=".35"/>'
          f'<text x="61" y="67.5" text-anchor="middle" font-size="17" font-weight="700" fill="#fff">{esc(mono)}</text>'
          f'<text x="100" y="58" font-size="22" font-weight="650" letter-spacing="-.5" fill="#fff">{esc(title)}</text>'
          f'<text x="100" y="79" class="mono" font-size="10.5" letter-spacing="1.6" fill="{c1}" fill-opacity=".95">'
          f'{esc(kicker.upper())}</text>'
          f'<text x="{w - 40}" y="60" text-anchor="end" font-size="18" fill="#fff" fill-opacity=".45">↗</text></g>')
    lines = wrap(desc, 58)
    t = "".join(f'<tspan x="38" dy="{0 if i == 0 else 20}">{esc(l)}</tspan>' for i, l in enumerate(lines[:2]))
    s.add(f'<g class="up" style="animation-delay:.2s"><text x="38" y="114" font-size="14" fill="#fff" '
          f'fill-opacity=".62">{t}</text></g>')
    g, px = ['<g class="up" style="animation-delay:.3s">'], 38
    for tag in tags:
        el, pw = pill(px, 148, tag, size=11.5, h=24)
        g.append(el)
        px += pw + 8
    lang = (info.get("primaryLanguage") or {})
    meta = f'★ {info.get("stargazerCount", 0)}'
    rx = w - 40
    g.append(f'<text x="{rx}" y="164.5" text-anchor="end" font-size="12.5" fill="#fff" fill-opacity=".55">{meta}</text>')
    if lang.get("name"):
        lx = rx - tw(meta, 12.5) - 18 - tw(lang["name"], 12.5)
        g.append(f'<circle cx="{lx - 10:.0f}" cy="160" r="4.5" fill="{lang.get("color") or "#aaa"}"/>'
                 f'<text x="{lx:.0f}" y="164.5" font-size="12.5" fill="#fff" fill-opacity=".55">{esc(lang["name"])}</text>')
    g.append("</g>")
    s.add("".join(g))
    return s.render()


def stack():
    rows = len(STACK)
    h = 60 + rows * 58 + 20
    s = Svg(W, h, seed=2)
    s.glass(36, 24, W - 72, h - 48, r=24)
    y = 58
    for ri, (label, items) in enumerate(STACK):
        d = .1 + ri * .12
        g = [f'<g class="up" style="animation-delay:{d:.2f}s">',
             f'<text x="72" y="{y + 20}" class="mono" font-size="11" letter-spacing="2" fill="#fff" fill-opacity=".42">'
             f'{esc(label.upper())}</text>']
        x = 200
        for name, slug in items:
            path = icon_path(slug)
            size = 13.5
            pw = tw(name, size) + (54 if path else 30)
            g.append(f'<rect x="{x:.0f}" y="{y}" width="{pw:.0f}" height="34" rx="17" fill="#fff" fill-opacity=".07" '
                     f'stroke="#fff" stroke-opacity=".13"/>')
            tx = x + 16
            if path:
                g.append(f'<path transform="translate({x + 15:.0f},{y + 9}) scale(.6667)" d="{path}" fill="#fff" fill-opacity=".9"/>')
                tx = x + 40
            g.append(f'<text x="{tx:.0f}" y="{y + 21.5}" font-size="{size}" font-weight="500" fill="#fff" '
                     f'fill-opacity=".86">{esc(name)}</text>')
            x += pw + 10
        g.append("</g>")
        s.add("".join(g))
        y += 58
    return s.render()


def activity(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    days = [d for wk in cal["weeks"] for d in wk["contributionDays"]]
    current, longest = streaks(days)
    tiles = [(cal["totalContributions"], "contributions this year"), (current, "day current streak"),
             (longest, "day longest streak"), (u["repositories"]["totalCount"], "public repositories"),
             (u["followers"]["totalCount"], "followers")]
    h = 400
    s = Svg(W, h, seed=3)
    gap, pad = 14, 36
    tw_ = (W - pad * 2 - gap * (len(tiles) - 1)) / len(tiles)
    for i, (num, label) in enumerate(tiles):
        x = pad + i * (tw_ + gap)
        d = .1 + i * .08
        s.glass(x, 28, tw_, 104, r=20, delay=d)
        s.add(f'<g class="up" style="animation-delay:{d + .1:.2f}s">'
              f'<text x="{x + 22:.0f}" y="82" font-size="38" font-weight="700" letter-spacing="-1.5" fill="url(#ink)">{num}</text>'
              f'<text x="{x + 22:.0f}" y="110" font-size="12.5" fill="#fff" fill-opacity=".5">{esc(label)}</text></g>')
    # heatmap
    s.glass(pad, 150, W - pad * 2, 222, r=22, delay=.5)
    weeks = cal["weeks"][-53:]
    cell, step = 12.5, 16
    gx = (W - (len(weeks) * step - (step - cell))) / 2 + 14
    gy = 206
    mx = max([d["contributionCount"] for d in days] + [1])
    shades = ["#3B2A7A", "#5B3FC4", "#8B5CF6", "#C4B5FD"]
    cells, months, last_m, last_x = [], [], None, None
    for wi, wk in enumerate(weeks):
        x = gx + wi * step
        for d in wk["contributionDays"]:
            wd = dt.date.fromisoformat(d["date"]).weekday()  # Mon=0
            row = (wd + 1) % 7  # Sun top, like GitHub
            c = d["contributionCount"]
            if c:
                lvl = min(3, int((c / mx) ** .5 * 4))
                fill = f'fill="{shades[lvl]}"'
            else:
                fill = 'fill="#fff" fill-opacity=".06"'
            cells.append(f'<rect x="{x:.1f}" y="{gy + row * step}" width="{cell}" height="{cell}" rx="3.5" {fill}/>')
        m = dt.date.fromisoformat(wk["contributionDays"][0]["date"]).strftime("%b")
        if m != last_m and wi < len(weeks) - 2 and (last_x is None or x - last_x > 40):
            last_x = x
            months.append(f'<text x="{x:.1f}" y="{gy - 12}" font-size="11" fill="#fff" fill-opacity=".4">{m}</text>')
            last_m = m
    s.css.append(".hm{animation:hm 1.4s ease-out .7s both}@keyframes hm{from{opacity:0;clip-path:inset(0 100% 0 0)}to{opacity:1;clip-path:inset(0 0 0 0)}}")
    s.add('<g class="hm">' + "".join(months) + "".join(cells) + "</g>")
    for lbl, row in (("Mon", 1), ("Wed", 3), ("Fri", 5)):
        s.add(f'<text x="{gx - 12:.0f}" y="{gy + row * step + 10}" text-anchor="end" font-size="10.5" '
              f'fill="#fff" fill-opacity=".35">{lbl}</text>')
    ly = gy + 7 * step + 20
    leg = W - pad - 30
    s.add(f'<text x="{leg:.0f}" y="{ly + 10}" text-anchor="end" font-size="11" fill="#fff" fill-opacity=".4">More</text>')
    for i, c in enumerate(reversed(shades)):
        s.add(f'<rect x="{leg - 52 - i * 15:.0f}" y="{ly}" width="11" height="11" rx="3" fill="{c}"/>')
    s.add(f'<rect x="{leg - 52 - 4 * 15:.0f}" y="{ly}" width="11" height="11" rx="3" fill="#fff" fill-opacity=".06"/>'
          f'<text x="{leg - 52 - 4 * 15 - 8:.0f}" y="{ly + 10}" text-anchor="end" font-size="11" fill="#fff" fill-opacity=".4">Less</text>')
    s.add(f'<text x="{pad + 28}" y="{ly + 10}" font-size="11" class="mono" letter-spacing="1.5" fill="#fff" fill-opacity=".4">'
          f'UPDATED {dt.date.today().strftime("%d %b %Y").upper()}</text>')
    return s.render()


def footer():
    s = Svg(W, 120, seed=1)
    s.glass(36, 22, W - 72, 76, r=38)
    s.add(f'<g class="up" style="animation-delay:.2s"><text x="{W / 2}" y="58" text-anchor="middle" font-size="18" '
          f'font-weight="600" fill="url(#ink)">Thanks for stopping by — let’s build something.</text>'
          f'<text x="{W / 2}" y="80" text-anchor="middle" class="mono" font-size="10.5" letter-spacing="2" fill="#fff" '
          f'fill-opacity=".4">HAND-DRAWN SVG · REFRESHED DAILY BY GITHUB ACTIONS</text></g>')
    return s.render()


def main():
    os.makedirs(OUT, exist_ok=True)
    u = fetch()
    files = {
        "hero.svg": hero(u),
        "now.svg": now(),
        "h-work.svg": heading("Selected work", "things I've built"),
        "h-stack.svg": heading("Toolbox", "what I build with"),
        "h-activity.svg": heading("Activity", "live from GitHub"),
        "stack.svg": stack(),
        "activity.svg": activity(u),
        "footer.svg": footer(),
    }
    for i, p in enumerate(PROJECTS):
        files[f"project-{i + 1}.svg"] = project(p, u, i)
    for name, content in files.items():
        with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
            f.write(content)
    print(f"wrote {len(files)} files to {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
