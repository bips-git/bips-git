#!/usr/bin/env python3
"""Generates the profile's SVG artwork (dark + light). Run: python3 assets/make.py
Plain SVG + CSS/SMIL animation, system fonts only, no external services.
Also writes assets/art/*.svg (illustrations alone), reused as depth layers by the 3D site."""
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
ART = OUT / "art"

SANS = "Inter, 'Segoe UI', Roboto, Ubuntu, 'Helvetica Neue', Arial, sans-serif"
SERIF = "'Iowan Old Style', 'Palatino Linotype', Palatino, 'Noto Serif', Georgia, serif"
MONO = "'JetBrains Mono', 'Cascadia Code', 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"

THEMES = {
    "dark": dict(
        mode="dark", bg="#0a0e1a", ink="#f4f6ff", sub="#a9b1d6", faint="#5b6390",
        glass="#ffffff", glass_a=0.055, stroke_a=0.12, dot="#ffffff", dot_a=0.06,
        a="#8b5cf6", b="#22d3ee", c="#f472b6", d="#34d399", blob_a=0.55,
        chip="#ffffff", chip_a=0.07, grain="1", grain_a=0.09, shade="#000000",
    ),
    "light": dict(
        mode="light", bg="#f7f7fc", ink="#141833", sub="#4a5170", faint="#8a90ad",
        glass="#ffffff", glass_a=0.62, stroke_a=0.9, dot="#141833", dot_a=0.05,
        a="#7c3aed", b="#0891b2", c="#db2777", d="#059669", blob_a=0.30,
        chip="#141833", chip_a=0.055, grain="0", grain_a=0.07, shade="#1b1f3b",
    ),
}

REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def grain_filter(uid, t):
    g = t["grain"]
    return (f'<filter id="gr{uid}" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" stitchTiles="stitch"/>'
            f'<feColorMatrix type="matrix" values="0 0 0 0 {g}  0 0 0 0 {g}  0 0 0 0 {g}  1.2 0 0 0 -.25"/></filter>')


# ---------------------------------------------------------------- shared aurora background (banner, terminal)
def aurora(t, w, h, uid):
    return f"""
  <defs>
    <clipPath id="clip{uid}"><rect width="{w}" height="{h}" rx="28"/></clipPath>
    <filter id="blur{uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="70"/></filter>
    {grain_filter(uid, t)}
    <linearGradient id="ink{uid}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{t['a']}"/><stop offset=".5" stop-color="{t['b']}"/><stop offset="1" stop-color="{t['c']}"/>
    </linearGradient>
  </defs>
  <g clip-path="url(#clip{uid})">
    <rect width="{w}" height="{h}" fill="{t['bg']}"/>
    <g filter="url(#blur{uid})" opacity="{t['blob_a']}">
      <circle class="b1" cx="{w*0.18:.0f}" cy="{h*0.2:.0f}" r="{h*0.55:.0f}" fill="{t['a']}"/>
      <circle class="b2" cx="{w*0.62:.0f}" cy="{h*1.0:.0f}" r="{h*0.5:.0f}" fill="{t['b']}"/>
      <circle class="b3" cx="{w*0.95:.0f}" cy="{h*0.1:.0f}" r="{h*0.45:.0f}" fill="{t['c']}"/>
    </g>
    <rect width="{w}" height="{h}" filter="url(#gr{uid})" opacity="{t['grain_a']}"/>
  </g>
  <rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="27.5" fill="none" stroke="{t['glass']}" stroke-opacity="{t['stroke_a']*0.8:.2f}"/>"""


BLOB_CSS = """
  .b1{animation:d1 18s ease-in-out infinite alternate}
  .b2{animation:d2 22s ease-in-out infinite alternate}
  .b3{animation:d3 26s ease-in-out infinite alternate}
  @keyframes d1{to{transform:translate(120px,60px)}}
  @keyframes d2{to{transform:translate(-160px,-50px)}}
  @keyframes d3{to{transform:translate(-90px,70px)}}"""


def chip(x, y, label, t, accent=None, size=15, pad=14, h=32, fill=None, fill_a=None, color=None):
    w = int(len(label) * size * 0.6 + pad * 2) + (14 if accent else 0)
    dot = f'<circle cx="{x+pad+1}" cy="{y+h/2}" r="4" fill="{accent}"/>' if accent else ""
    tx = x + pad + (14 if accent else 0)
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" '
        f'fill="{fill or t["chip"]}" fill-opacity="{fill_a if fill_a is not None else t["chip_a"]}" stroke="{accent or t["glass"]}" stroke-opacity="{0.45 if accent else t["stroke_a"]*0.6:.2f}"/>'
        f'{dot}<text x="{tx}" y="{y+h/2+size*0.36:.1f}" font-family="{MONO}" font-size="{size}" fill="{color or t["sub"]}">{esc(label)}</text>',
        w,
    )


def chips(x, y, labels, t, gap=10, **kw):
    out = []
    for lab in labels:
        s, w = chip(x, y, lab, t, **kw)
        out.append(s)
        x += w + gap
    return "".join(out)


# ---------------------------------------------------------------- banner
def banner(name, t):
    W, H = 1200, 360
    cx, cy = 1010, 182
    rings = [  # rx, ry, tilt, dur, colour, dot radius, reverse
        (150, 44, -18, 9, t["b"], 7, False),
        (178, 58, 14, 14, t["c"], 5, True),
        (122, 34, 4, 7, t["d"], 4, False),
    ]
    back, front, defs = [], [], []
    for i, (rx, ry, tilt, dur, col, r, rev) in enumerate(rings):
        sw = 0 if rev else 1
        d = f"M {cx-rx},{cy} a {rx},{ry} 0 1,{sw} {2*rx},0 a {rx},{ry} 0 1,{sw} {-2*rx},0"
        defs.append(f'<path id="o{i}" d="{d}"/>'
                    f'<clipPath id="f{i}"><rect x="{cx-rx-20}" y="{cy}" width="{2*rx+40}" height="{ry+30}"/></clipPath>')
        ring = f'<use href="#o{i}" fill="none" stroke="{col}" stroke-opacity="{{op}}" stroke-width="1.4"/>'
        dot = (f'<circle r="{r}" fill="{col}"><animateMotion dur="{dur}s" repeatCount="indefinite"><mpath href="#o{i}"/></animateMotion></circle>'
               f'<circle r="{r*2.6}" fill="{col}" opacity=".18"><animateMotion dur="{dur}s" repeatCount="indefinite"><mpath href="#o{i}"/></animateMotion></circle>')
        g = f'transform="rotate({tilt} {cx} {cy})"'
        back.append(f'<g {g}>{ring.format(op=".18")}{dot}</g>')
        front.append(f'<g {g}><g clip-path="url(#f{i})">{ring.format(op=".55")}{dot}</g></g>')
    light = t["mode"] == "light"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Bipul. Assistant Professor of English, Linux tinkerer and free-software believer, from India.">
  <style>{BLOB_CSS}
  .caret{{animation:blink 1.1s steps(1) infinite}} @keyframes blink{{50%{{opacity:0}}}}
  .rise{{opacity:0;animation:rise .9s cubic-bezier(.2,.8,.2,1) forwards}}
  .r2{{animation-delay:.15s}} .r3{{animation-delay:.3s}} .r4{{animation-delay:.45s}}
  @keyframes rise{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
  .bob{{animation:bob 6s ease-in-out infinite}} @keyframes bob{{50%{{transform:translateY(-6px)}}}}
  {REDUCED}
  @media (prefers-reduced-motion: reduce){{.rise{{opacity:1}}}}
  </style>{aurora(t, W, H, 'B')}
  <defs>{''.join(defs)}
    <radialGradient id="sph" cx=".35" cy=".3" r=".8">
      <stop offset="0" stop-color="{'#ffffff' if light else '#3a3f7a'}"/>
      <stop offset=".55" stop-color="{'#e9e6ff' if light else '#1a1d45'}"/>
      <stop offset="1" stop-color="{'#c9c3f5' if light else '#0b0d26'}"/>
    </radialGradient>
    <radialGradient id="hi" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>
    <radialGradient id="shadow" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{t['shade']}" stop-opacity=".45"/><stop offset="1" stop-color="{t['shade']}" stop-opacity="0"/></radialGradient>
  </defs>
  <!-- 3D orbits: back halves pass behind the sphere, front halves in front -->
  <ellipse cx="{cx}" cy="{cy+112}" rx="80" ry="12" fill="url(#shadow)"/>
  {''.join(back)}
  <g class="bob">
    <circle cx="{cx}" cy="{cy}" r="74" fill="url(#sph)" stroke="{t['glass']}" stroke-opacity="{t['stroke_a']*0.8:.2f}"/>
    <ellipse cx="{cx-24}" cy="{cy-34}" rx="30" ry="18" fill="url(#hi)" opacity="{'.9' if light else '.35'}"/>
    <text x="{cx}" y="{cy+22}" text-anchor="middle" font-family="{SERIF}" font-size="62" font-style="italic" fill="url(#inkB)">Aa</text>
  </g>
  {''.join(front)}

  <g class="rise">
    <rect x="72" y="64" width="104" height="32" rx="16" fill="{t['chip']}" fill-opacity="{t['chip_a']}" stroke="{t['glass']}" stroke-opacity="{t['stroke_a']*0.6:.2f}"/>
    <circle cx="92" cy="80" r="5" fill="{t['d']}"><animate attributeName="opacity" values="1;.35;1" dur="2.4s" repeatCount="indefinite"/></circle>
    <text x="106" y="85.5" font-family="{MONO}" font-size="14" fill="{t['sub']}">India</text>
  </g>
  <text class="rise r2" x="68" y="176" font-family="{SANS}" font-size="92" font-weight="800" letter-spacing="-3" fill="{t['ink']}">Bipul<tspan fill="url(#inkB)">.</tspan></text>
  <text class="rise r3" x="73" y="224" font-family="{SANS}" font-size="22" font-weight="500" fill="{t['sub']}">Assistant Professor of English  ·  Linux tinkerer  ·  Free-software believer</text>
  <g class="rise r4">
    <text x="73" y="286" font-family="{MONO}" font-size="18" fill="{t['faint']}">$ <tspan fill="{t['ink']}">echo</tspan> <tspan fill="{t['b']}">"Words are free. Code should be too."</tspan></text>
    <rect class="caret" x="540" y="270" width="10" height="21" rx="2" fill="{t['b']}"/>
  </g>
</svg>
"""
    (OUT / f"banner-{name}.svg").write_text(svg)


# ---------------------------------------------------------------- terminal (dark in both themes)
def terminal():
    """fastfetch with the Arch logo, then whoami and the motto, like the terminal on bipul.org."""
    t = THEMES["dark"]
    W, H = 1200, 700
    ARCH = [
        "                  -`", "                 .o+`", "                `ooo/", "               `+oooo:",
        "              `+oooooo:", "              -+oooooo+:", "            `/:-:++oooo+:", "           `/++++/+++++++:",
        "          `/++++++++++++++:", "         `/+++ooooooooooooo/`", "        ./ooosssso++osssssso+`",
        "       .oossssso-````/ossssss+`", "      -osssssso.      :ssssssso.", "     :osssssss/        osssso+++.",
        "    /ossssssss/        +ssssooo/-", "  `/ossssso+/:-        -:/+osssso+-", " `+sso+:-`                 `.-/+oso:",
        "`++:.                           `-/+/", ".`                                 `/",
    ]
    stops = [(0, "#a5e8ff"), (.45, "#03b1fc"), (.75, "#1793d1"), (1, "#007aff")]   # Arch blue, light at the peak

    def ramp(x):
        for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
            if x <= p1:
                return mix(c0, c1, (x - p0) / (p1 - p0))
        return stops[-1][1]

    def seg(x, y, label, fill, ink):
        w = len(label) * 10.2 + 22
        return (f'<rect x="{x}" y="{y-17}" width="{w:.0f}" height="25" rx="12.5" fill="{fill}"/>'
                f'<text x="{x+11}" y="{y+1}" font-family="{MONO}" font-size="15" font-weight="700" fill="{ink}">{esc(label)}</text>', w)

    def show(b, d=".35"):
        return f'<animate attributeName="opacity" from="0" to="1" begin="{b:.2f}s" dur="{d}s" fill="freeze"/>'

    body, n = [], [0]

    def prompt(y, cmd, delay):
        s1, w1 = seg(56, y, "bipul", t["a"], "#0b0d1f")
        s2, w2 = seg(56 + w1 + 6, y, "~", "#1e2550", t["b"])
        cx0 = 56 + w1 + w2 + 22
        i = n[0]; n[0] += 1
        body.append(f'''
    <g opacity="0">{s1}{s2}{show(delay, ".25")}</g>''')
        if cmd:
            cw = int((len(cmd) + 1) * 11.6)
            body.append(f'''
    <clipPath id="c{i}"><rect x="{cx0-2:.0f}" y="{y-20}" width="0" height="28"><animate attributeName="width" from="0" to="{cw}" begin="{delay+0.2:.2f}s" dur="{len(cmd)*0.055:.2f}s" fill="freeze"/></rect></clipPath>
    <text clip-path="url(#c{i})" x="{cx0:.0f}" y="{y+1}" font-family="{MONO}" font-size="19" font-weight="600" fill="{t['ink']}">{esc(cmd)}</text>''')
        return cx0, delay + 0.2 + len(cmd) * 0.055 + 0.25

    # 1 · fastfetch
    _, d = prompt(118, "fastfetch", 0.5)
    ly, lh = 158, 17.2
    for i, line in enumerate(ARCH):
        body.append(f'\n    <text xml:space="preserve" opacity="0" x="64" y="{ly + i*lh:.1f}" font-family="{MONO}" font-size="14.4" fill="{ramp(i/(len(ARCH)-1))}" filter="url(#lg)">{esc(line)}{show(d + i*0.03, ".3")}</text>')
    ix, iy, row = 470, 160, 0
    info = [("title",), ("sep",),
            ("OS", "Arch Linux · CachyOS x86_64"), ("Kernel", "Linux 7.3.8-cachyos"), ("Shell", "zsh 5.9"), ("WM", "Hyprland + Quickshell"),
            ("sep",), ("CPU", "AMD Ryzen 5 7520U (8)"), ("GPU", "AMD Radeon 610M"), ("Editor", "Neovim"),
            ("sep",), ("Day job", "Asst. Professor of English"), ("Night job", "OpenBSD Wi-Fi driver (MT7920)"), ("Trackers", "0")]
    y = iy
    for item in info:
        b = d + 0.3 + row * 0.07; row += 1
        if item[0] == "title":
            body.append(f'\n    <text opacity="0" x="{ix}" y="{y}" font-family="{MONO}" font-size="19" font-weight="700"><tspan fill="{t["b"]}">bipul</tspan><tspan fill="{t["sub"]}">@</tspan><tspan fill="{t["a"]}">ideapad</tspan>{show(b)}</text>')
            y += 20
        elif item[0] == "sep":
            body.append(f'\n    <line opacity="0" x1="{ix}" y1="{y-6}" x2="{W-64}" y2="{y-6}" stroke="#ffffff" stroke-opacity=".22" stroke-dasharray="7 4">{show(b)}</line>')
            y += 14
        else:
            k, v = item
            body.append(f'\n    <text xml:space="preserve" opacity="0" x="{ix}" y="{y}" font-family="{MONO}" font-size="16.5"><tspan fill="#7dd3fc">{esc(k)}</tspan><tspan x="{ix+118}" fill="#ffffff" fill-opacity=".25">│ </tspan><tspan fill="{t["ink"]}">{esc(v)}</tspan>{show(b)}</text>')
            y += 25
    blocks = "".join(f'<rect x="{ix + i*30}" y="{y+2}" width="30" height="18" fill="{c}"/>' for i, c in
                     enumerate(["#1e2233", "#fb7185", t["d"], "#fbbf24", "#007aff", t["a"], t["b"], "#ffffff"]))
    body.append(f'\n    <g opacity="0">{blocks}{show(d + 0.3 + row*0.07)}</g>')
    d += 1.9

    # 2 · whoami
    y = 530
    _, d = prompt(y, "whoami", d)
    body.append(f'''
    <text xml:space="preserve" opacity="0" x="60" y="{y+34}" font-family="{MONO}" font-size="17"><tspan fill="{t["ink"]}" font-weight="700">Bipul</tspan><tspan fill="{t["faint"]}">  ·  </tspan><tspan fill="{t["sub"]}">teaches English by day, takes machines apart by night</tspan>{show(d)}</text>''')
    d += 0.6

    # 3 · the motto
    y += 70
    _, d = prompt(y, "cat ~/.motto", d)
    body.append(f'''
    <text opacity="0" x="60" y="{y+38}" font-family="{SERIF}" font-style="italic" font-size="24" fill="url(#inkT)">“Software, like language, belongs to everyone who uses it.”{show(d)}</text>''')
    d += 0.6
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Terminal running fastfetch: the Arch Linux logo next to bipul@ideapad, Arch Linux (CachyOS) with Hyprland and Quickshell, Ryzen 5 7520U, day job Assistant Professor of English, night job an OpenBSD Wi-Fi driver, zero trackers. whoami: Bipul, teaches English by day, takes machines apart by night. Motto: Software, like language, belongs to everyone who uses it.">
  <style>{BLOB_CSS} {REDUCED}
  @media (prefers-reduced-motion: reduce){{[opacity="0"]{{opacity:1}}}}</style>{aurora(t, W, H, 'T')}
  <defs>
    <linearGradient id="bd" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['a']}" stop-opacity=".8"/><stop offset=".45" stop-color="#ffffff" stop-opacity=".06"/><stop offset="1" stop-color="{t['b']}" stop-opacity=".6"/></linearGradient>
    <linearGradient id="bar" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".07"/><stop offset="1" stop-color="#ffffff" stop-opacity=".02"/></linearGradient>
    <linearGradient id="inkT" x1="0" x2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset=".5" stop-color="{t['b']}"/><stop offset="1" stop-color="{t['c']}"/></linearGradient>
    <filter id="ds" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="18" stdDeviation="18" flood-color="#000" flood-opacity=".45"/></filter>
    <filter id="lg" x="-5%" y="-50%" width="110%" height="200%"><feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <rect x="20" y="20" width="{W-40}" height="{H-40}" rx="20" fill="#060812" fill-opacity=".8" filter="url(#ds)"/>
  <rect x="20" y="20" width="{W-40}" height="{H-40}" rx="20" fill="none" stroke="url(#bd)" stroke-width="1.5"/>
  <path d="M20,40 a20,20 0 0 1 20,-20 h{W-80} a20,20 0 0 1 20,20 v34 h-{W-40} z" fill="url(#bar)"/>
  <circle cx="52" cy="47" r="7" fill="#ff5f57"/><circle cx="76" cy="47" r="7" fill="#febc2e"/><circle cx="100" cy="47" r="7" fill="#28c840"/>
  <rect x="{W/2-100}" y="33" width="200" height="28" rx="14" fill="#ffffff" fill-opacity=".05" stroke="#ffffff" stroke-opacity=".08"/>
  <text x="{W/2}" y="52" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t['sub']}">bipul@ideapad <tspan fill="{t['faint']}">—</tspan> zsh</text>
  <text x="{W-48}" y="52" text-anchor="end" font-family="{MONO}" font-size="12" fill="{t['faint']}">utf-8  ·  bipul.org</text>
  <line x1="20" y1="74" x2="{W-20}" y2="74" stroke="#ffffff" stroke-opacity=".07"/>{''.join(body)}
</svg>
"""
    (OUT / "terminal.svg").write_text(svg)


# ---------------------------------------------------------------- isometric helpers
C30, S30 = 0.866, 0.5


def iso(x0, y0, u, v, w):
    return (x0 + (u - v) * C30, y0 + (u + v) * S30 - w)


def poly(pts, fill, extra=""):
    return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}" {extra}/>'


def box(x0, y0, a, b, h, col, t, z=0, u0=0, v0=0):
    def P(u, v, w):
        return iso(x0, y0, u0 + u, v0 + v, z + w)
    top = [P(0, 0, h), P(a, 0, h), P(a, b, h), P(0, b, h)]
    right = [P(a, 0, 0), P(a, b, 0), P(a, b, h), P(a, 0, h)]
    left = [P(0, b, 0), P(a, b, 0), P(a, b, h), P(0, b, h)]
    light = t["mode"] == "light"
    st = f'stroke="#ffffff" stroke-opacity="{.5 if light else .14}" stroke-width=".8"'
    return (poly(left, mix(col, "#000000", .18 if light else .38), st)
            + poly(right, mix(col, "#000000", .06 if light else .18), st)
            + poly(top, mix(col, "#ffffff", .4 if light else .25), st))


# ---------------------------------------------------------------- illustrations (in each card's coordinates)
def art_fixionary(t, ox, oy, uid):
    """A floating stack of dictionary index cards; the top one is Fixionary's own entry."""
    light = t["mode"] == "light"
    paper = "#ffffff" if light else "#161b3d"
    edge = mix(t["b"], paper, .55)
    cards = []
    for dx, dy, rot, op in [(26, 22, -2, .45), (13, 11, -6, .7)]:
        cards.append(f'<g transform="translate({ox+dx},{oy+dy}) rotate({rot}) skewX(-8)"><rect width="196" height="128" rx="12" fill="{paper}" fill-opacity="{op}" stroke="{edge}" stroke-opacity=".5"/></g>')
    top = f'''<g transform="translate({ox},{oy}) rotate(-10) skewX(-8)">
      <rect width="196" height="128" rx="12" fill="{paper}" stroke="{edge}" stroke-opacity=".9" filter="url(#lift{uid})"/>
      <rect x="14" y="14" width="4" height="22" rx="2" fill="{t['b']}"/>
      <text x="26" y="32" font-family="{SERIF}" font-size="22" font-weight="700" fill="{t['ink']}">fix·ion·ar·y</text>
      <text x="26" y="52" font-family="{MONO}" font-size="11" fill="{t['b']}">/ˈfɪkʃənəri/  <tspan font-family="{SERIF}" font-style="italic" fill="{t['sub']}">noun</tspan></text>
      <text x="26" y="78" font-family="{SERIF}" font-size="13.5" fill="{t['sub']}">1. a dictionary that</text>
      <text x="26" y="96" font-family="{SERIF}" font-size="13.5" fill="{t['sub']}">fixes what others broke.</text>
      <line x1="26" y1="110" x2="170" y2="110" stroke="{edge}" stroke-opacity=".6" stroke-dasharray="3 4"/>
    </g>'''
    return f'<ellipse cx="{ox+110}" cy="{oy+190}" rx="120" ry="16" fill="url(#sh{uid})"/><g class="float">{"".join(cards)}{top}</g>'


def art_investment(t, ox, oy, uid):
    """Isometric bars of a growing SIP, a glowing growth curve and a floating rupee coin."""
    hs = [26, 40, 58, 82, 112]
    cols = [mix(t["d"], t["b"], i / 6) for i in range(5)]
    bars, tops = [], []
    for i, h in enumerate(hs):
        bars.append(box(ox, oy, 18, 18, h, cols[i], t, u0=i * 26))
        tops.append(iso(ox, oy, i * 26 + 9, 9, h + 10))
    d = f"M {tops[0][0]:.1f},{tops[0][1]:.1f} " + " ".join(
        f"S {(tops[i-1][0]+tops[i][0])/2:.1f},{min(tops[i-1][1], tops[i][1]) - 2:.1f} {tops[i][0]:.1f},{tops[i][1]:.1f}" for i in range(1, 5))
    L = 260
    curve = (f'<path d="{d}" fill="none" stroke="{t["d"]}" stroke-width="7" stroke-opacity=".18" stroke-linecap="round"/>'
             f'<path d="{d}" fill="none" stroke="{t["d"]}" stroke-width="2.5" stroke-linecap="round" stroke-dasharray="{L}" stroke-dashoffset="{L}">'
             f'<animate attributeName="stroke-dashoffset" from="{L}" to="0" dur="2.2s" begin=".4s" fill="freeze"/></path>'
             f'<circle cx="{tops[-1][0]:.1f}" cy="{tops[-1][1]:.1f}" r="4.5" fill="{t["d"]}"><animate attributeName="r" values="4.5;7;4.5" dur="2s" repeatCount="indefinite"/></circle>')
    cx, cy = tops[-1][0] - 6, tops[-1][1] - 50
    coin = (f'<g class="float"><ellipse cx="{cx}" cy="{cy+5}" rx="21" ry="21" fill="{mix(t["d"], "#000000", .35)}"/>'
            f'<ellipse cx="{cx}" cy="{cy}" rx="21" ry="21" fill="{mix(t["d"], "#ffffff", .15)}" stroke="#ffffff" stroke-opacity=".35"/>'
            f'<text x="{cx}" y="{cy+8}" text-anchor="middle" font-family="{SANS}" font-size="23" font-weight="800" fill="{mix(t["d"], "#000000", .55)}">₹</text></g>')
    sx, sy = iso(ox, oy, 60, 9, 0)
    return f'<ellipse cx="{sx:.1f}" cy="{sy+12:.1f}" rx="90" ry="14" fill="url(#sh{uid})"/>' + "".join(bars) + curve + coin


def art_aws(t, ox, oy, uid):
    """An isometric server stack with blinking status lights."""
    out = []
    for k, z in enumerate((0, 34, 68)):
        col = mix(t["c"], t["a"], k / 3)
        out.append(box(ox, oy, 120, 76, 24, col, t, z=z))
        for j, (u, led) in enumerate([(14, t["d"]), (26, t["d"]), (38, "#febc2e")]):
            x, y = iso(ox, oy, u, 76, z + 12)
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.6" fill="{led}"><animate attributeName="opacity" values="1;.2;1" dur="{1.1 + .37*j + .29*k:.2f}s" repeatCount="indefinite"/></circle>')
        a, b = iso(ox, oy, 56, 76, z + 8), iso(ox, oy, 110, 76, z + 8)
        a2, b2 = iso(ox, oy, 56, 76, z + 16), iso(ox, oy, 110, 76, z + 16)
        out.append(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" stroke="#ffffff" stroke-opacity=".25"/>'
                   f'<line x1="{a2[0]:.1f}" y1="{a2[1]:.1f}" x2="{b2[0]:.1f}" y2="{b2[1]:.1f}" stroke="#ffffff" stroke-opacity=".25"/>')
    sx, sy = iso(ox, oy, 60, 38, 0)
    return f'<ellipse cx="{sx:.1f}" cy="{sy+26:.1f}" rx="120" ry="20" fill="url(#sh{uid})"/><g class="float">' + "".join(out) + "</g>"


# ---------------------------------------------------------------- project cards
CARDS = {
    "fixionary": dict(
        w=720, accent="b", art=art_fixionary, art_at=(470, 74), art_box=(430, 10, 290, 290),
        kicker="ANDROID APP  ·  KOTLIN", title="Fixionary",
        lines=["An offline English dictionary", "that respects you. No ads, no", "tracking, no internet permission."],
        tags=["Jetpack Compose", "Material 3", "GPL-3.0"], cta="github.com/bips-git/fixionary  →",
        alt="Fixionary: an offline English dictionary for Android. No ads, no tracking, no internet permission. Kotlin, Jetpack Compose, GPL-3.0."),
    "investment": dict(
        w=456, accent="d", art=art_investment, art_at=(318, 168), art_box=(250, 10, 206, 290),
        kicker="FREE COURSE  ·  INVESTING", title="Zero to Hero",
        lines=["SIPs & mutual funds,", "in plain English."],
        tags=["Education only"], cta="Read it online  →",
        alt="Investing: Zero to Hero. A free plain-English course on SIPs, mutual funds and investing apps in India. For education only."),
    "awsmgr-tui": dict(
        w=1200, h=230, accent="c", art=art_aws, art_at=(1020, 112), art_box=(880, 0, 320, 230),
        kicker="TERMINAL APP  ·  PYTHON", title="awsmgr-tui",
        lines=["A keyboard-driven terminal UI for AWS EC2: instances, volumes, snapshots and AMIs."],
        tags=["Python", "TUI", "AWS", "Built openly with AI"], cta="codeberg.org/bips-git/awsmgr-tui  →",
        alt="awsmgr-tui: a terminal UI for managing AWS EC2 instances, volumes, snapshots and AMIs. Python. Built openly with AI."),
}


def card_defs(key, t, uid):
    acc = t[CARDS[key]["accent"]]
    light = t["mode"] == "light"
    base1 = mix(acc, "#ffffff", .86) if light else mix(acc, "#070914", .86)
    base2 = mix(t["a"], "#ffffff", .92) if light else mix(t["a"], "#070914", .9)
    return f"""
    <linearGradient id="base{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{base2}"/><stop offset="1" stop-color="{base1}"/></linearGradient>
    <radialGradient id="glow{uid}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{acc}" stop-opacity="{.35 if light else .45}"/><stop offset="1" stop-color="{acc}" stop-opacity="0"/></radialGradient>
    <radialGradient id="spot{uid}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffffff" stop-opacity="{.55 if light else .10}"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
    <radialGradient id="sh{uid}" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{t['shade']}" stop-opacity="{.25 if light else .55}"/><stop offset="1" stop-color="{t['shade']}" stop-opacity="0"/></radialGradient>
    <linearGradient id="bd{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{acc}" stop-opacity=".75"/><stop offset=".5" stop-color="{acc}" stop-opacity=".05"/><stop offset="1" stop-color="{t['a']}" stop-opacity=".5"/></linearGradient>
    <filter id="lift{uid}" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="14" stdDeviation="12" flood-color="{t['shade']}" flood-opacity="{.22 if light else .55}"/></filter>
    {grain_filter(uid, t)}"""


def card(key, name, t):
    c = CARDS[key]
    W, H = c["w"], c.get("h", 300)
    acc = t[c["accent"]]
    wide = W >= 1000
    uid = key[:3]
    title_size = 44 if W > 500 else 36
    line_size = 18 if W > 500 else 17
    line0 = 128 if not wide else 132
    lines = "".join(
        f'<text x="40" y="{line0 + i*26}" font-family="{SANS}" font-size="{line_size}" fill="{t["sub"]}">{esc(s)}</text>'
        for i, s in enumerate(c["lines"]))
    chip_y = H - 96 if not wide else 152
    cta_y = H - 34 if not wide else H - 26
    ax, ay = c["art_at"]
    art = c["art"](t, ax, ay, uid)
    bx, by, bw, bh = c["art_box"]
    glow_r = max(H, 260) * .75
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(c['alt'])}">
  <style>
  .spot{{animation:spot 12s ease-in-out infinite alternate}}
  @keyframes spot{{0%{{transform:translate({W*.15:.0f}px,{-H*.2:.0f}px)}}100%{{transform:translate({W*.85:.0f}px,{H*.3:.0f}px)}}}}
  .float{{animation:float 6s ease-in-out infinite}} @keyframes float{{50%{{transform:translateY(-7px)}}}}
  {REDUCED}</style>
  <defs><clipPath id="clip{uid}"><rect width="{W}" height="{H}" rx="26"/></clipPath>{card_defs(key, t, uid)}</defs>
  <g clip-path="url(#clip{uid})">
    <rect width="{W}" height="{H}" fill="url(#base{uid})"/>
    <circle cx="{bx + bw*.55:.0f}" cy="{H*.55:.0f}" r="{glow_r:.0f}" fill="url(#glow{uid})"/>
    <circle class="spot" cx="0" cy="0" r="{max(H, 240)*.9:.0f}" fill="url(#spot{uid})"/>
    <rect width="{W}" height="{H}" filter="url(#gr{uid})" opacity="{t['grain_a']}"/>
  </g>
  <rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="25.5" fill="none" stroke="url(#bd{uid})" stroke-width="1.5"/>
  <rect x="40" y="29" width="4" height="17" rx="2" fill="{acc}"/>
  <text x="54" y="43" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{acc}">{esc(c['kicker'])}</text>
  <text x="38" y="{92 if not wide else 98}" font-family="{SANS}" font-size="{title_size}" font-weight="800" letter-spacing="-1.2" fill="{t['ink']}">{esc(c['title'])}</text>
  {lines}
  {chips(40, chip_y, c['tags'], t, size=13, pad=12, h=28)}
  <text x="40" y="{cta_y}" font-family="{MONO}" font-size="14" font-weight="600" fill="{acc}">{esc(c['cta'])}</text>
  {art}
</svg>
"""
    (OUT / f"card-{key}-{name}.svg").write_text(svg)
    # the illustration alone, transparent and STILL, for the website. Animations inside an <img>
    # repaint every frame on the CPU; the site animates the whole image with CSS instead (GPU, free).
    still = re.sub(r"<animate\w*\b[^>]*/>|<animate\w*\b[^>]*>.*?</animate\w*>", "", art, flags=re.S)
    (ART / f"{key}-{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{bw}" height="{bh}" viewBox="{bx} {by} {bw} {bh}" aria-hidden="true">'
        f'<defs>{card_defs(key, t, uid)}</defs>{still}</svg>\n')


# ---------------------------------------------------------------- affiliation badge (institute emblem embedded)
def affiliation(name, t):
    import base64
    W, H = 1200, 120
    em = base64.b64encode((OUT / "hit-emblem.png").read_bytes()).decode()
    light = t["mode"] == "light"
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Assistant Professor of English at Haldia Institute of Technology, India.">
  <style>.spot{{animation:spot 10s ease-in-out infinite alternate}} @keyframes spot{{to{{transform:translateX({W*.7:.0f}px)}}}} {REDUCED}</style>
  <defs>
    <clipPath id="ac"><rect width="{W}" height="{H}" rx="24"/></clipPath>
    <linearGradient id="ab" x1="0" x2="1"><stop offset="0" stop-color="{mix('#1b8a3a', t['bg'], .82 if light else .8)}"/><stop offset="1" stop-color="{mix(t['a'], t['bg'], .9)}"/></linearGradient>
    <radialGradient id="as" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#ffffff" stop-opacity="{.5 if light else .08}"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
    <linearGradient id="abd" x1="0" x2="1"><stop offset="0" stop-color="#22a447" stop-opacity=".7"/><stop offset=".6" stop-color="{t['a']}" stop-opacity=".08"/><stop offset="1" stop-color="{t['a']}" stop-opacity=".35"/></linearGradient>
    <filter id="aes" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="{t['shade']}" flood-opacity="{.2 if light else .5}"/></filter>
    {grain_filter('A', t)}
  </defs>
  <g clip-path="url(#ac)">
    <rect width="{W}" height="{H}" fill="url(#ab)"/>
    <circle class="spot" cx="120" cy="60" r="220" fill="url(#as)"/>
    <rect width="{W}" height="{H}" filter="url(#grA)" opacity="{t['grain_a']}"/>
  </g>
  <rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="23.25" fill="none" stroke="url(#abd)" stroke-width="1.5"/>
  <circle cx="74" cy="60" r="42" fill="#ffffff" filter="url(#aes)"/>
  <image href="data:image/png;base64,{em}" x="38" y="24" width="72" height="72"/>
  <text x="140" y="46" font-family="{MONO}" font-size="13" letter-spacing="1.5" fill="{'#15803d' if light else '#4ade80'}">WHERE I TEACH</text>
  <text x="139" y="80" font-family="{SANS}" font-size="28" font-weight="800" letter-spacing="-.6" fill="{t['ink']}">Haldia Institute of Technology</text>
  <text x="{W-44}" y="56" text-anchor="end" font-family="{SANS}" font-size="18" font-weight="600" fill="{t['ink']}">Assistant Professor of English</text>
  <text x="{W-44}" y="82" text-anchor="end" font-family="{SERIF}" font-style="italic" font-size="18" fill="{t['sub']}">India</text>
</svg>
"""
    (OUT / f"affiliation-{name}.svg").write_text(svg)


# ---------------------------------------------------------------- footer
def footer(name, t):
    W, H = 1200, 110
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Words are free. Code should be too.">
  <style>.w{{animation:wave 8s linear infinite}} @keyframes wave{{to{{transform:translateX(-200px)}}}} {REDUCED}</style>
  <defs><linearGradient id="fg" x1="0" x2="1"><stop offset="0" stop-color="{t['a']}"/><stop offset=".5" stop-color="{t['b']}"/><stop offset="1" stop-color="{t['c']}"/></linearGradient>
  <clipPath id="fc"><rect width="{W}" height="{H}"/></clipPath></defs>
  <g clip-path="url(#fc)"><path class="w" d="{'M0,78 ' + ' '.join('q50,-18 100,0 t100,0' for _ in range(8))}" fill="none" stroke="url(#fg)" stroke-width="2.5" stroke-linecap="round" opacity=".8"/></g>
  <text x="{W/2}" y="44" text-anchor="middle" font-family="{SERIF}" font-style="italic" font-size="26" fill="{t['sub']}">Words are free. <tspan fill="url(#fg)" font-weight="700">Code should be too.</tspan></text>
</svg>
"""
    (OUT / f"footer-{name}.svg").write_text(svg)


if __name__ == "__main__":
    ART.mkdir(exist_ok=True)
    terminal()
    for n, t in THEMES.items():
        banner(n, t)
        affiliation(n, t)
        footer(n, t)
        for k in CARDS:
            card(k, n, t)
    print("\n".join(sorted(str(p.relative_to(OUT)) for p in OUT.rglob("*.svg"))))
