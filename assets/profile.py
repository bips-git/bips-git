#!/usr/bin/env python3
"""Builds the GitHub profile artwork: static SVG panels, dark + light.
Run: python3 assets/profile.py   (needs Pillow; reads Poppins from site/fonts)

Style: quiet "instrument panel". Dot grid, hairlines, corner ticks, small tracked labels,
one cyan to violet accent and the pink full stop from bipul.org. Poppins is embedded
(subset woff2, OFL) so the panels look the same on every device. No animation."""
import base64
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "panels"
FONTS = HERE.parent / "site" / "fonts"
WEIGHTS = (400, 600, 700)
_b64 = {w: base64.b64encode((FONTS / f"poppins-{w}.woff2").read_bytes()).decode() for w in WEIGHTS}
_pil = {}

THEMES = {
    "dark": dict(panel="#0b0f19", panel2="#0f1422", line="#ffffff", line_a=.09, grid_a=.055,
                 ink="#e9eef7", sub="#9aa4b8", faint="#5f6a80", a="#22d3ee", b="#8b5cf6", pink="#f472b6",
                 glow_a=.20, pill="#ffffff", pill_a=.05, tick_a=.55, shadow=.0),
    "light": dict(panel="#ffffff", panel2="#f6f8fb", line="#0f172a", line_a=.12, grid_a=.07,
                  ink="#0f172a", sub="#475467", faint="#8a94a6", a="#0891b2", b="#7c3aed", pink="#db2777",
                  glow_a=.10, pill="#0f172a", pill_a=.045, tick_a=.45, shadow=.0),
}


# ---------- helpers ----------
def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def width(text, size, weight=400, track=0):
    key = (size, weight)
    if key not in _pil:
        _pil[key] = ImageFont.truetype(str(FONTS / f"poppins-{weight}.woff2"), size)
    return _pil[key].getlength(text) + track * max(len(text) - 1, 0)


def wrap(text, size, weight, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if width(trial, size, weight) <= maxw:
            cur = trial
        else:
            lines.append(cur); cur = word
    return lines + [cur] if cur else lines


def T(x, y, s, size, weight=400, fill="", track=0, anchor="start", extra=""):
    ls = f' letter-spacing="{track}"' if track else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="P" font-size="{size}" font-weight="{weight}"'
            f' fill="{fill}" text-anchor="{anchor}"{ls}{extra}>{esc(s)}</text>')


def label(x, y, s, t, color=None, anchor="start"):
    """Small uppercase tracked label: the panel's 'instrument' voice."""
    return T(x, y, s.upper(), 13, 600, color or t["faint"], track=2.4, anchor=anchor)


def pill(x, y, s, t, size=14, h=30, pad=14):
    w = width(s, size, 400) + pad * 2
    return (f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h}" rx="{h/2}" fill="{t["pill"]}" fill-opacity="{t["pill_a"]}"'
            f' stroke="{t["line"]}" stroke-opacity="{t["line_a"]}"/>'
            + T(x + pad, y + h / 2 + size * .36, s, size, 400, t["sub"])), w


def pills(x, y, items, t, gap=8, maxw=None, **kw):
    out, cx, cy = [], x, y
    for s in items:
        w = width(s, kw.get("size", 14), 400) + kw.get("pad", 14) * 2
        if maxw and cx + w > x + maxw:
            cx, cy = x, cy + kw.get("h", 30) + gap
        svg, w = pill(cx, cy, s, t, **kw)
        out.append(svg); cx += w + gap
    return "".join(out)


def fonts_css(weights=WEIGHTS):
    return "".join(f"@font-face{{font-family:P;font-weight:{w};src:url(data:font/woff2;base64,{_b64[w]}) format('woff2')}}"
                   for w in weights)


def frame(t, W, H, body, alt, weights=WEIGHTS, glow=(1, 0), rx=22):
    """Panel: background, dot grid, soft glow, hairline border, HUD corner ticks."""
    gx, gy = glow
    k = 16  # tick length
    ticks = "".join(
        f'<path d="M{x0},{y0+k*sy} v{-k*sy} h{k*sx}" fill="none" stroke="url(#acc)" stroke-width="2" stroke-linecap="round" opacity="{t["tick_a"]}"/>'
        for x0, y0, sx, sy in [(12, 12, 1, 1), (W - 12, 12, -1, 1), (12, H - 12, 1, -1), (W - 12, H - 12, -1, -1)])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(alt)}">
<title>{esc(alt)}</title>
<style>{fonts_css(weights)}</style>
<defs>
  <linearGradient id="acc" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset="1" stop-color="{t['b']}"/></linearGradient>
  <linearGradient id="accx" x1="0" x2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset="1" stop-color="{t['b']}"/></linearGradient>
  <radialGradient id="glow" cx="{gx}" cy="{gy}" r=".75"><stop offset="0" stop-color="{t['b']}" stop-opacity="{t['glow_a']}"/><stop offset=".45" stop-color="{t['a']}" stop-opacity="{t['glow_a']*.35}"/><stop offset="1" stop-color="{t['a']}" stop-opacity="0"/></radialGradient>
  <pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="1.5" cy="1.5" r="1.1" fill="{t['line']}" fill-opacity="{t['grid_a']}"/></pattern>
  <clipPath id="clip"><rect x="1" y="1" width="{W-2}" height="{H-2}" rx="{rx}"/></clipPath>
</defs>
<g clip-path="url(#clip)">
  <rect width="{W}" height="{H}" fill="{t['panel']}"/>
  <rect width="{W}" height="{H}" fill="url(#grid)"/>
  <rect width="{W}" height="{H}" fill="url(#glow)"/>
</g>
<rect x="1" y="1" width="{W-2}" height="{H-2}" rx="{rx}" fill="none" stroke="{t['line']}" stroke-opacity="{t['line_a']}" stroke-width="1.5"/>
{ticks}
{body}
</svg>
"""


def hair(x1, y, x2, t, op=1):
    return f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{t["line"]}" stroke-opacity="{t["line_a"]*op}"/>'


def write(name, svg):
    (OUT / name).write_text(svg)


# ---------- dot-matrix B (same idea as the particle name on bipul.org) ----------
def glyph_dots(ch, size, gap):
    font = ImageFont.truetype(str(FONTS / "poppins-700.woff2"), size)
    x0, y0, x1, y1 = font.getbbox(ch)
    im = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4), 0)
    ImageDraw.Draw(im).text((2 - x0, 2 - y0), ch, font=font, fill=255)
    px = im.load()
    pts = [(x, y) for y in range(gap // 2, im.height, gap) for x in range(gap // 2, im.width, gap) if px[x, y] > 150]
    return pts, im.width, im.height


def hex2(c): return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
def mix(c1, c2, f): return "#" + "".join(f"{round(a + (b - a) * f):02x}" for a, b in zip(hex2(c1), hex2(c2)))


# ---------- panels ----------
def hero(n, t):
    W, H = 1200, 460
    b = []
    # top meta row
    b.append(f'<rect x="64" y="56" width="26" height="3" rx="1.5" fill="url(#accx)"/>')
    b.append(label(102, 62, "bipul.org", t, t["sub"]))
    b.append(label(102 + width("BIPUL.ORG", 13, 600, 2.4) + 16, 62, "·  Based in India", t))
    # name + pink full stop
    nx, ny, ns = 60, 196, 112
    b.append(T(nx, ny, "Bipul", ns, 700, t["ink"], track=-2))
    dot_x = nx + width("Bipul", ns, 700, -2) + 14
    b.append(f'<circle cx="{dot_x:.1f}" cy="{ny-10}" r="11" fill="{t["pink"]}"/>')
    b.append(T(64, 252, "Assistant Professor of English", 30, 600, "url(#accx)"))
    b.append(T(64, 294, "Linux tinkerer and free-software advocate,", 22, 400, t["sub"]))
    b.append(T(64, 326, "learning how systems work, in public.", 22, 400, t["sub"]))

    # emblem: reticle + dot-matrix B
    cx, cy = 968, 200
    b.append(f'<circle cx="{cx}" cy="{cy}" r="130" fill="{t["panel2"]}" fill-opacity=".7" stroke="{t["line"]}" stroke-opacity="{t["line_a"]}"/>')
    b.append(f'<circle cx="{cx}" cy="{cy}" r="146" fill="none" stroke="url(#acc)" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="2 7"/>')
    for ang in range(0, 360, 90):
        b.append(f'<rect x="{cx-1}" y="{cy-156}" width="2" height="16" rx="1" fill="{t["a"]}" transform="rotate({ang} {cx} {cy})"/>')
    pts, gw, gh = glyph_dots("B", 214, 11)
    ox, oy = cx - gw / 2 + 6, cy - gh / 2
    dots = []
    for x, y in pts:
        f = min(max((x / gw) * .45 + (y / gh) * .55, 0), 1)
        dots.append(f'<circle cx="{ox+x:.1f}" cy="{oy+y:.1f}" r="3.8" fill="{mix(t["a"], t["b"], f)}"/>')
    b.append(f'<g>{"".join(dots)}</g>')
    b.append(f'<circle cx="{ox+gw+16:.1f}" cy="{oy+gh-8:.1f}" r="7" fill="{t["pink"]}"/>')

    # status strip
    y0 = 372
    b.append(hair(40, y0, W - 40, t))
    cells = [("Day", "Teaching English"), ("Night", "Systems & kernels"),
             ("Daily driver", "Arch Linux · CachyOS"), ("Building", "OpenBSD Wi-Fi driver")]
    cw = (W - 128) / 4
    for i, (k, v) in enumerate(cells):
        x = 64 + i * cw
        if i:
            b.append(f'<line x1="{x-24:.1f}" y1="{y0+22}" x2="{x-24:.1f}" y2="{H-22}" stroke="{t["line"]}" stroke-opacity="{t["line_a"]}"/>')
        b.append(label(x, y0 + 36, k, t))
        b.append(T(x, y0 + 66, v, 20, 600, t["ink"]))
    alt = ("Bipul. Assistant Professor of English. Linux tinkerer and free-software advocate, learning how systems work, in public. "
           "Based in India. Day: teaching English. Night: systems and kernels. Daily driver: Arch Linux, CachyOS. Building: an OpenBSD Wi-Fi driver.")
    write(f"hero-{n}.svg", frame(t, W, H, "\n".join(b), alt, glow=(1, 0)))


def check(cx, cy, color):
    return f'<path d="M{cx-4.5},{cy+.5} l3,3 l6,-6.5" fill="none" stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>'


def now(n, t):
    W, H = 1200, 340
    b = []
    b.append(label(64, 64, "Now building", t, t["a"]))
    # status pill
    s = "In progress"
    pw = width(s.upper(), 13, 600, 2.4) + 44
    b.append(f'<rect x="{W-64-pw:.1f}" y="44" width="{pw:.1f}" height="30" rx="15" fill="{t["pink"]}" fill-opacity=".1" stroke="{t["pink"]}" stroke-opacity=".35"/>')
    b.append(f'<circle cx="{W-64-pw+18:.1f}" cy="59" r="4" fill="{t["pink"]}"/>')
    b.append(label(W - 64 - pw + 30, 63.5, s, t, t["pink"]))
    b.append(T(64, 118, "A Wi-Fi driver for OpenBSD", 34, 700, t["ink"], track=-.5))
    b.append(T(64, 156, "My laptop's MediaTek MT7920 chip has no OpenBSD driver yet, so I'm writing one in C,", 19, 400, t["sub"]))
    b.append(T(64, 186, "pair-programming with Claude and testing it inside a virtual machine.", 19, 400, t["sub"]))
    steps = ["Chip detected", "Firmware runs", "Finds networks", "WPA2 connect", "Wi-Fi 5 speeds", "Stability tests"]
    done = 5
    x0, x1, y = 116, W - 116, 250
    xs = [x0 + i * (x1 - x0) / (len(steps) - 1) for i in range(len(steps))]
    b.append(f'<line x1="{x0}" y1="{y}" x2="{x1}" y2="{y}" stroke="{t["line"]}" stroke-opacity="{t["line_a"]*1.4}" stroke-width="2" stroke-dasharray="3 6" stroke-linecap="round"/>')
    b.append(f'<rect x="{x0}" y="{y-1.5}" width="{xs[done-1]-x0:.1f}" height="3" rx="1.5" fill="url(#accx)"/>')
    for i, (x, s) in enumerate(zip(xs, steps)):
        if i < done:
            b.append(f'<circle cx="{x:.1f}" cy="{y}" r="13" fill="{mix(t["a"], t["b"], i/(len(steps)-1))}"/>')
            b.append(check(x, y, t["panel"]))
        else:
            b.append(f'<circle cx="{x:.1f}" cy="{y}" r="13" fill="{t["panel"]}" stroke="{t["pink"]}" stroke-width="2"/>')
            b.append(f'<circle cx="{x:.1f}" cy="{y}" r="4.5" fill="{t["pink"]}"/>')
        b.append(label(x, y - 26, f"{i+1:02d}", t, anchor="middle"))
        b.append(T(x, y + 44, s, 17, 600 if i < done else 400, t["ink"] if i < done else t["sub"], anchor="middle"))
    alt = ("Now building: a Wi-Fi driver for OpenBSD, for the MediaTek MT7920 chip, written in C with Claude and tested in a virtual machine. "
           "Done: chip detected, firmware runs, finds networks, WPA2 connect, Wi-Fi 5 speeds. In progress: stability tests.")
    write(f"now-{n}.svg", frame(t, W, H, "\n".join(b), alt, glow=(0, 1)))


# 56x56 line icons, drawn in the accent gradient
ICONS = {
    "book": '<path d="M8 14 q10-5 20 0 v32 q-10-5-20 0z M48 14 q-10-5-20 0 v32 q10-5 20 0z"/><path d="M14 22 h8 M14 29 h8 M34 22 h8 M34 29 h8"/>',
    "chart": '<path d="M8 46 h40"/><path d="M11 38 l10-10 8 6 14-16"/><circle cx="43" cy="18" r="3"/><circle cx="21" cy="28" r="2.4"/><circle cx="29" cy="34" r="2.4"/>',
    "stack": '<rect x="9" y="9" width="38" height="11" rx="3"/><rect x="9" y="23" width="38" height="11" rx="3"/><rect x="9" y="37" width="38" height="11" rx="3"/><path d="M15 14.5 h.1 M15 28.5 h.1 M15 42.5 h.1"/><path d="M35 14.5 h7 M35 28.5 h7 M35 42.5 h7"/>',
    "prompt": '<rect x="7" y="10" width="42" height="36" rx="6"/><path d="M15 23 l6 5 -6 5"/><path d="M25 34 h12"/>',
}


def card(key, n, t, idx, kind, title, desc, tags, icon, alt):
    W, H = 590, 350
    b = []
    b.append(f'<rect x="36" y="38" width="64" height="64" rx="16" fill="{t["panel2"]}" stroke="{t["line"]}" stroke-opacity="{t["line_a"]}"/>')
    b.append(f'<g transform="translate(40 42)" fill="none" stroke="url(#acc)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>')
    b.append(label(120, 66, f"{idx:02d}", t))
    b.append(label(158, 66, kind, t, t["a"]))
    # arrow button
    b.append(f'<circle cx="{W-58}" cy="70" r="20" fill="none" stroke="{t["line"]}" stroke-opacity="{t["line_a"]*1.6}"/>')
    b.append(f'<path d="M{W-64},76 l12,-12 M{W-61},64 h9 v9" fill="none" stroke="{t["ink"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(T(36, 160, title, 36, 700, t["ink"], track=-.5))
    for i, line in enumerate(wrap(desc, 21, 400, W - 72)[:3]):
        b.append(T(36, 202 + i * 31, line, 21, 400, t["sub"]))
    b.append(pills(36, H - 70, tags, t, size=16, h=34, pad=14))
    write(f"card-{key}-{n}.svg", frame(t, W, H, "\n".join(b), alt, glow=(1, 0), rx=20))


CARDS = [
    ("fixionary", "Android app", "Fixionary", "An offline English dictionary. No ads, no tracking, not even the internet permission.",
     ["Kotlin", "Jetpack Compose", "GPL-3.0"], "book",
     "Fixionary: an offline English dictionary for Android. No ads, no tracking, no internet permission. Kotlin, Jetpack Compose, GPL-3.0."),
    ("investment", "Free course", "Investing: Zero to Hero", "A plain-English course on SIPs, mutual funds and investing apps in India. For education only.",
     ["Education", "Static site", "Codeberg Pages"], "chart",
     "Investing: Zero to Hero. A free plain-English course on SIPs, mutual funds and investing apps in India. For education only."),
    ("awsmgr", "Terminal app", "awsmgr-tui", "A terminal UI to manage AWS EC2 instances, volumes, snapshots and AMIs from the keyboard.",
     ["Python", "TUI", "Built with AI"], "stack",
     "awsmgr-tui: a terminal UI for managing AWS EC2 instances, volumes, snapshots and AMIs. Python. Built openly with AI."),
    ("site", "Website", "bipul.org", "My home on the web, with a working shell inside. Plain HTML, CSS and JavaScript. Zero trackers.",
     ["HTML", "CSS", "JavaScript", "Cloudflare"], "prompt",
     "bipul.org: my personal website with a working shell inside. Plain HTML, CSS and JavaScript, zero trackers."),
]


def toolkit(n, t):
    W, H = 1200, 296
    b = [label(64, 64, "Toolkit", t, t["a"])]
    cols = [("Systems", ["Arch Linux", "CachyOS", "Hyprland", "Quickshell", "OpenBSD"]),
            ("Languages", ["C", "Kotlin", "Python", "JavaScript", "QML"]),
            ("Workflow", ["Neovim", "Git", "Claude (AI pair)", "Codeberg"])]
    cw = (W - 128) / 3
    for i, (k, items) in enumerate(cols):
        x = 64 + i * cw
        if i:
            b.append(f'<line x1="{x-22:.1f}" y1="100" x2="{x-22:.1f}" y2="{H-40}" stroke="{t["line"]}" stroke-opacity="{t["line_a"]}"/>')
        b.append(T(x, 118, k, 21, 600, t["ink"]))
        b.append(pills(x, 138, items, t, size=16, h=34, pad=14, maxw=cw - 40))
    alt = ("Toolkit. Systems: Arch Linux, CachyOS, Hyprland, Quickshell, OpenBSD. Languages: C, Kotlin, Python, JavaScript, QML. "
           "Workflow: Neovim, Git, Claude as an AI pair, Codeberg.")
    write(f"toolkit-{n}.svg", frame(t, W, H, "\n".join(b), alt, glow=(0, 0)))


def footer(n, t):
    W, H = 1200, 120
    b = [f'<rect x="0" y="19.5" width="{W}" height="1" fill="url(#accx)" opacity=".7"/>',
         f'<circle cx="{W/2}" cy="20" r="5" fill="{t["pink"]}"/>']
    s1, s2 = "Words are free. ", "Code should be too."
    w1, w2 = width(s1, 24, 400), width(s2, 24, 700)
    x = (W - w1 - w2) / 2
    b.append(T(x, 76, s1, 24, 400, t["sub"]))
    b.append(T(x + w1, 76, s2, 24, 700, "url(#txt)"))
    b.append(label(W / 2, 108, "bipul.org", t, anchor="middle"))
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Words are free. Code should be too.">
<title>Words are free. Code should be too.</title>
<style>{fonts_css((400, 600, 700))}</style>
<defs><linearGradient id="accx" x1="0" x2="1"><stop offset="0" stop-color="{t['a']}" stop-opacity="0"/><stop offset=".2" stop-color="{t['a']}"/><stop offset=".8" stop-color="{t['b']}"/><stop offset="1" stop-color="{t['b']}" stop-opacity="0"/></linearGradient>
<linearGradient id="txt" x1="0" x2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset="1" stop-color="{t['b']}"/></linearGradient></defs>
{chr(10).join(b)}
</svg>
"""
    write(f"footer-{n}.svg", svg)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for n, t in THEMES.items():
        hero(n, t); now(n, t); toolkit(n, t); footer(n, t)
        for i, c in enumerate(CARDS, 1):
            card(c[0], n, t, i, *c[1:])
    for p in sorted(OUT.glob("*.svg")):
        print(f"{p.stat().st_size//1024:4d} KB  {p.name}")
