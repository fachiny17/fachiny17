#!/usr/bin/env python3
"""Build the hand-designed (non-live) assets: banner, About card, section headers.

Edit the CONFIG block, run `python scripts/build_static_assets.py`, commit the
regenerated files in ./assets.  Nothing here needs the network.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from theme import MONO, PALETTES, SANS, esc, open_svg  # noqa: E402

# ----------------------------------------------------------------- CONFIG ----
NAME_FIRST = "IHEANYI,"
NAME_SECOND = "FAVOUR CHISOM"
ROLES = [
    "Mechanical Engineering · Final Year",
    "AI / ML Practitioner",
    "Software Developer",
]
CHIPS = [("Nigeria", None), ("UTC+1", None), ("Open to collaborate", "live")]
ABOUT = [  # (key, value-kind, value)   kind: str | list
    ("location", "str", "Nigeria"),
    ("background", "str", "Mechanical Engineering (final year)"),
    ("focus", "list", ["AI / ML", "Software development", "Continuous learning"]),
    ("open_to", "str", "AI/ML · software dev · mechanical engineering"),
    ("off_duty", "list", ["Football", "Short-distance athletics"]),
]
SECTIONS = [  # file stem, number, title, tag
    ("about", "01", "About me", "// who I am"),
    ("stack", "02", "Tech stack", "// what I build with"),
    ("numbers", "03", "GitHub in numbers", "// live · refreshed daily"),
    ("projects", "04", "Featured projects", "// most starred first"),
    ("snake", "05", "Contribution graph", "// the snake is hungry"),
    ("connect", "06", "Let's connect", "// say hello"),
]
OUT = Path(__file__).resolve().parent.parent / "assets"


# ----------------------------------------------------------------- banner ----
def gear_points(cx, cy, teeth, r_root, r_tip, r_hole=None):
    pts = []
    hp = math.pi / teeth  # half pitch
    for i in range(teeth):
        a = i * 2 * hp * 1.0
        for da, rr in [(-0.95, r_root), (-0.55, r_root), (-0.30, r_tip), (0.30, r_tip), (0.55, r_root), (0.95, r_root)]:
            ang = a + da * hp
            pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def banner(t):
    W, H = 1200, 340
    dark = t["name"] == "dark"
    bg1, bg2 = ("#0a0f1a", "#111b2f") if dark else ("#f6f9fd", "#e7f0f9")
    dot = "#1e2a3f" if dark else "#c6d4e4"
    ink = "#f1f5f9" if dark else "#0b1220"
    css = f"""
    @keyframes spin{{to{{transform:rotate(360deg)}}}}
    @keyframes spinr{{to{{transform:rotate(-360deg)}}}}
    @keyframes blink{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
    @keyframes role{{0%{{opacity:0;transform:translateY(12px)}}4%{{opacity:1;transform:none}}29%{{opacity:1;transform:none}}33.3%{{opacity:0;transform:translateY(-12px)}}100%{{opacity:0}}}}
    @keyframes flow{{to{{stroke-dashoffset:-60}}}}
    @keyframes node{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}
    @keyframes pulse{{0%{{r:4;opacity:.9}}100%{{r:12;opacity:0}}}}
    @keyframes fadeUp{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
    .gear{{transform-box:fill-box;transform-origin:center;animation:spin 70s linear infinite}}
    .gear2{{transform-box:fill-box;transform-origin:center;animation:spinr 40s linear infinite}}
    .cur{{animation:blink 1.05s steps(1) infinite}}
    .role{{opacity:0;animation:role 10.5s ease-in-out infinite}}
    .r1{{opacity:1}} .r2{{animation-delay:3.5s}} .r3{{animation-delay:7s}}
    .flow{{stroke-dasharray:8 52;animation:flow 2.6s linear infinite}}
    .node{{animation:node 3.2s ease-in-out infinite}}
    .pulse{{animation:pulse 2.8s ease-out infinite}}
    .up{{animation:fadeUp .9s cubic-bezier(.2,.7,.2,1) both}}
    @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.r1{{opacity:1}}}}
    """
    defs = f"""
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg1}"/><stop offset="1" stop-color="{bg2}"/></linearGradient>
    <radialGradient id="g1" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{t['c1']}" stop-opacity="{t['glow']}"/><stop offset="1" stop-color="{t['c1']}" stop-opacity="0"/></radialGradient>
    <radialGradient id="g2" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{t['c2']}" stop-opacity="{t['glow'] * .8}"/><stop offset="1" stop-color="{t['c2']}" stop-opacity="0"/></radialGradient>
    <radialGradient id="g3" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="{t['c3']}" stop-opacity="{t['glow'] * .55}"/><stop offset="1" stop-color="{t['c3']}" stop-opacity="0"/></radialGradient>
    <linearGradient id="nm" x1="0" x2="1"><stop offset="0" stop-color="{t['c1']}"/><stop offset="1" stop-color="{t['c2']}"/></linearGradient>
    <linearGradient id="gearfill" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['c3']}" stop-opacity=".22"/><stop offset="1" stop-color="{t['c3']}" stop-opacity=".04"/></linearGradient>
    <pattern id="dots" width="26" height="26" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.1" fill="{dot}"/></pattern>
    <linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="1"/><stop offset=".55" stop-color="#fff" stop-opacity=".35"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
    <mask id="dotmask"><rect width="{W}" height="{H}" fill="url(#fade)"/></mask>
    <linearGradient id="edge" x1="0" x2="1"><stop offset="0" stop-color="{t['c1']}" stop-opacity="0"/><stop offset=".3" stop-color="{t['c1']}"/><stop offset=".7" stop-color="{t['c2']}"/><stop offset="1" stop-color="{t['c2']}" stop-opacity="0"/></linearGradient>
    <clipPath id="round"><rect width="{W}" height="{H}" rx="22"/></clipPath>
    """
    o = [open_svg(W, H, t, f"{NAME_FIRST} {NAME_SECOND} — banner", defs, css)]
    o.append('<g clip-path="url(#round)">')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#dotmask)" opacity=".9"/>')
    o.append(f'<ellipse cx="980" cy="120" rx="360" ry="260" fill="url(#g1)"/>')
    o.append(f'<ellipse cx="180" cy="340" rx="420" ry="200" fill="url(#g2)"/>')
    o.append(f'<ellipse cx="960" cy="190" rx="170" ry="150" fill="url(#g3)"/>')

    # ---- right: gear + neural network ------------------------------------
    gx, gy = 955, 170
    o.append(f'<g class="gear"><polygon points="{gear_points(gx, gy, 14, 112, 130)}" fill="url(#gearfill)" '
             f'stroke="{t["c3"]}" stroke-width="1.6" stroke-opacity=".75" stroke-linejoin="round"/></g>')
    o.append(f'<circle cx="{gx}" cy="{gy}" r="96" fill="none" stroke="{t["c3"]}" stroke-opacity=".25"/>')
    o.append(f'<g class="gear2"><circle cx="{gx}" cy="{gy}" r="74" fill="none" stroke="{t["c1"]}" stroke-opacity=".4" '
             f'stroke-dasharray="3 9" stroke-width="1.6"/></g>')
    layers = [(790, 3), (890, 4), (990, 4), (1090, 2)]
    nodes = []
    for lx, n in layers:
        nodes.append([(lx, gy + (i - (n - 1) / 2) * 62) for i in range(n)])
    k = 0
    for a, b in zip(nodes, nodes[1:]):
        for (x1, y1) in a:
            for (x2, y2) in b:
                o.append(f'<line x1="{x1}" y1="{y1:.0f}" x2="{x2}" y2="{y2:.0f}" stroke="{t["c1"]}" stroke-opacity=".16"/>')
                if k % 5 == 0:
                    o.append(f'<line class="flow" style="animation-delay:{(k % 7) * .37:.2f}s" x1="{x1}" y1="{y1:.0f}" x2="{x2}" y2="{y2:.0f}" '
                             f'stroke="{t["c1"]}" stroke-width="1.8" stroke-linecap="round"/>')
                k += 1
    cols = [t["c1"], t["c2"], t["c1"], t["c3"]]
    for li, layer in enumerate(nodes):
        for ni, (x, y) in enumerate(layer):
            c = cols[li]
            o.append(f'<circle class="node" style="animation-delay:{(li * 4 + ni) * .23:.2f}s" cx="{x}" cy="{y:.0f}" r="8.5" '
                     f'fill="{bg1}" stroke="{c}" stroke-width="2"/>')
            o.append(f'<circle cx="{x}" cy="{y:.0f}" r="3.2" fill="{c}"/>')
    ox, oy = nodes[-1][0]
    o.append(f'<circle class="pulse" cx="{ox}" cy="{oy:.0f}" r="4" fill="none" stroke="{t["c3"]}" stroke-width="2"/>')

    # ---- left: text ---------------------------------------------------------
    o.append(f'<g class="up">'
             f'<text x="64" y="84" font-family="{MONO}" font-size="15" fill="{t["c1"]}">~/fachiny17 <tspan fill="{t["faint"]}">$</tspan> whoami'
             f'<tspan class="cur" fill="{t["c1"]}"> ▌</tspan></text></g>')
    o.append(f'<g class="up" style="animation-delay:.12s"><text x="62" y="152" font-size="50" font-weight="800" letter-spacing="-1" fill="{ink}">'
             f'{esc(NAME_FIRST)} <tspan fill="url(#nm)">{esc(NAME_SECOND)}</tspan></text></g>')
    o.append(f'<g class="up" style="animation-delay:.24s"><rect x="64" y="180" width="4" height="28" rx="2" fill="{t["c3"]}"/></g>')
    for i, r in enumerate(ROLES):
        o.append(f'<text class="role r{i + 1}" x="82" y="203" font-size="25" font-weight="500" fill="{t["text"]}">{esc(r)}</text>')
    # chips
    x = 64
    for label, kind in CHIPS:
        w = 26 + len(label) * 7.3 + (14 if kind else 0)
        o.append(f'<g class="up" style="animation-delay:.4s"><rect x="{x}" y="250" width="{w:.0f}" height="32" rx="16" '
                 f'fill="{t["card2"]}" fill-opacity="{.85 if dark else .9}" stroke="{t["border"]}"/>')
        tx = x + 14
        if kind == "live":
            o.append(f'<circle cx="{x + 18}" cy="266" r="4" fill="{t["c4"]}"/>'
                     f'<circle class="pulse" cx="{x + 18}" cy="266" r="4" fill="none" stroke="{t["c4"]}"/>')
            tx = x + 31
        o.append(f'<text x="{tx:.0f}" y="270.5" font-family="{MONO}" font-size="12.5" fill="{t["text"]}">{esc(label)}</text></g>')
        x += w + 10
    o.append(f'<rect x="40" y="{H - 2}" width="{W - 80}" height="2" fill="url(#edge)"/>')
    o.append("</g>")
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="22" fill="none" stroke="{t["border"]}"/>')
    o.append("</svg>")
    return "".join(o)


# ------------------------------------------------------------- about card ----
def about_card(t):
    W = 830
    rows = len(ABOUT)
    H = 78 + 30 + rows * 26 + 26 + 30
    o = [open_svg(W, H, t, "About me", "", "@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}.cur{animation:blink 1.05s steps(1) infinite}")]
    o.append(f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="{t["card"]}" stroke="{t["border"]}"/>')
    o.append(f'<path d="M.5 16.5A16 16 0 0 1 16.5 .5H{W - 16.5}A16 16 0 0 1 {W - .5} 16.5V44H.5Z" fill="{t["card2"]}"/>')
    o.append(f'<line x1=".5" x2="{W - .5}" y1="44" y2="44" stroke="{t["border"]}"/>')
    for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
        o.append(f'<circle cx="{26 + i * 20}" cy="22" r="6" fill="{c}"/>')
    o.append(f'<text x="{W / 2}" y="26" text-anchor="middle" font-family="{MONO}" font-size="12" fill="{t["faint"]}">fachiny17 — about.json</text>')
    y = 78
    o.append(f'<text x="28" y="{y}" font-family="{MONO}" font-size="13.5" fill="{t["c4"]}">❯ <tspan fill="{t["text"]}">cat</tspan> <tspan fill="{t["c1"]}">about.json</tspan></text>')
    y += 30
    o.append(f'<text x="28" y="{y}" font-family="{MONO}" font-size="13.5" fill="{t["faint"]}">{{</text>')
    for i, (k, kind, v) in enumerate(ABOUT):
        y += 26
        comma = "," if i < rows - 1 else ""
        if kind == "str":
            val = f'<tspan fill="{t["c4"]}">"{esc(v)}"</tspan>'
        else:
            inner = f'<tspan fill="{t["faint"]}">, </tspan>'.join(f'<tspan fill="{t["c4"]}">"{esc(x)}"</tspan>' for x in v)
            val = f'<tspan fill="{t["faint"]}">[</tspan>{inner}<tspan fill="{t["faint"]}">]</tspan>'
        o.append(f'<text x="52" y="{y}" font-family="{MONO}" font-size="13.5" fill="{t["faint"]}" style="animation:none">'
                 f'<tspan fill="{t["c2"]}">"{k}"</tspan>: {val}{comma}</text>')
    y += 26
    o.append(f'<text x="28" y="{y}" font-family="{MONO}" font-size="13.5" fill="{t["faint"]}">}}<tspan class="cur" fill="{t["c1"]}"> ▌</tspan></text>')
    o.append("</svg>")
    return "".join(o)


# --------------------------------------------------------- section headers ----
def section(t, num, title, tag):
    W, H = 830, 64
    uid = f"{t['name']}{num}"
    defs = (f'<linearGradient id="ln{uid}" x1="0" x2="1"><stop offset="0" stop-color="{t["c1"]}"/>'
            f'<stop offset=".5" stop-color="{t["c2"]}" stop-opacity=".6"/><stop offset="1" stop-color="{t["c2"]}" stop-opacity="0"/></linearGradient>')
    o = [open_svg(W, H, t, title, defs)]
    o.append(f'<text x="2" y="38" font-family="{MONO}" font-size="14" font-weight="700" fill="{t["c1"]}">{num}</text>')
    o.append(f'<rect x="34" y="22" width="2" height="22" rx="1" fill="{t["border"]}"/>')
    o.append(f'<text x="50" y="41" font-size="24" font-weight="800" letter-spacing="-.3" fill="{t["text"]}">{esc(title)}</text>')
    o.append(f'<text x="{W - 2}" y="38" text-anchor="end" font-family="{MONO}" font-size="12" fill="{t["faint"]}">{esc(tag)}</text>')
    o.append(f'<rect x="0" y="55" width="{W}" height="2" rx="1" fill="url(#ln{uid})"/>')
    o.append("</svg>")
    return "".join(o)


# ----------------------------------------------------------------- footer ----
def footer_banner(t):
    W, H = 1200, 150
    dark = t["name"] == "dark"
    css = """
    @keyframes drift{to{transform:translateX(-300px)}}
    @keyframes driftr{to{transform:translateX(300px)}}
    @keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
    .w1{animation:drift 9s linear infinite}.w2{animation:driftr 14s linear infinite}
    .txt{animation:bob 4s ease-in-out infinite}
    @media (prefers-reduced-motion:reduce){*{animation:none!important}}
    """
    def wave(y, amp, off=0):
        d = f"M{-300 + off},{y}"
        for i in range(-1, 6):
            x = i * 300 + off
            d += f" q75,{-amp} 150,0 t150,0"
        return d + f" V{H + 10} H{-300 + off} Z"
    defs = (f'<linearGradient id="wg" x1="0" x2="1"><stop offset="0" stop-color="{t["c1"]}"/><stop offset="1" stop-color="{t["c2"]}"/></linearGradient>'
            f'<clipPath id="fr"><rect width="{W}" height="{H}" rx="22"/></clipPath>')
    o = [open_svg(W, H, t, "Thanks for stopping by", defs, css)]
    o.append('<g clip-path="url(#fr)">')
    o.append(f'<g class="w2" opacity="{.10 if dark else .12}"><path d="{wave(104, 26, 80)}" fill="url(#wg)"/></g>')
    o.append(f'<g class="w1" opacity="{.18 if dark else .2}"><path d="{wave(118, 22)}" fill="url(#wg)"/></g>')
    o.append(f'<g class="w1" opacity="{.35 if dark else .35}"><path d="{wave(134, 16, 40)}" fill="url(#wg)"/></g>')
    o.append("</g>")
    o.append(f'<g class="txt"><text x="{W / 2}" y="52" text-anchor="middle" font-size="24" font-weight="700" fill="{t["text"]}">'
             f'Thanks for stopping by</text>'
             f'<text x="{W / 2}" y="78" text-anchor="middle" font-family="{MONO}" font-size="13" fill="{t["muted"]}">'
             f'// let\'s build something useful together</text></g>')
    o.append("</svg>")
    return "".join(o)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for tn, t in PALETTES.items():
        (OUT / f"banner-{tn}.svg").write_text(banner(t), encoding="utf-8")
        (OUT / f"about-{tn}.svg").write_text(about_card(t), encoding="utf-8")
        (OUT / f"footer-{tn}.svg").write_text(footer_banner(t), encoding="utf-8")
        for stem, num, title, tag in SECTIONS:
            (OUT / f"section-{stem}-{tn}.svg").write_text(section(t, num, title, tag), encoding="utf-8")
    print("static assets written to", OUT)


if __name__ == "__main__":
    main()
