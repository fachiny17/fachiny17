"""Shared design tokens and tiny SVG helpers for the profile assets.

Every asset is rendered twice (dark + light) so the README can swap them with
<picture> and `prefers-color-scheme`.  No external fonts or services are used:
the SVGs are fully self-contained, so they never "go down".
"""
from __future__ import annotations

import zlib
from html import escape

SANS = "'Inter','Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"

PALETTES = {
    "dark": dict(
        name="dark",
        page="#0d1117",
        card="#0f1623",
        card2="#131c2b",
        border="#1f2a3b",
        grid="#1a2434",
        text="#e6edf3",
        muted="#8b98ab",
        faint="#5b6b82",
        c1="#22d3ee",  # cyan   - brand
        c2="#818cf8",  # indigo
        c3="#fbbf24",  # amber  - the "mechanical" warmth
        c4="#34d399",  # emerald
        c5="#f472b6",  # pink
        glow=0.55,
    ),
    "light": dict(
        name="light",
        page="#ffffff",
        card="#ffffff",
        card2="#f3f6fa",
        border="#d5dde8",
        grid="#e7ecf3",
        text="#0f172a",
        muted="#566377",
        faint="#8a96a8",
        c1="#0891b2",  # cyan   - brand (matches the original profile)
        c2="#4f46e5",
        c3="#d97706",
        c4="#059669",
        c5="#db2777",
        glow=0.25,
    ),
}


def esc(s: object) -> str:
    return escape(str(s), quote=True)


def fmt(n: int | float) -> str:
    """1234 -> '1,234'."""
    return f"{int(round(n)):,}"


def trunc(s: str, n: int) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def wrap(s: str, width: int, max_lines: int) -> list[str]:
    """Greedy word wrap with an ellipsis on the last line if truncated."""
    words = (s or "").split()
    lines: list[str] = []
    cur = ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if len(trial) <= width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = trunc(lines[-1] + " …", width)
    return lines


# ---------------------------------------------------------------- icons ----
# Hand-drawn 16x16 line icons (stroke only) so there is no icon-font dependency.
ICONS = {
    "commit": '<circle cx="8" cy="8" r="3"/><path d="M1 8h4M11 8h4"/>',
    "pr": (
        '<circle cx="4" cy="3.5" r="1.8"/><circle cx="4" cy="12.5" r="1.8"/>'
        '<circle cx="12" cy="12.5" r="1.8"/><path d="M4 5.3v5.4M12 10.7V6.8a2 2 0 0 0-2-2H8.6M10.2 2.9 8.5 4.8l1.7 1.7"/>'
    ),
    "issue": '<circle cx="8" cy="8" r="6"/><circle cx="8" cy="8" r="1.1" fill="currentColor"/>',
    "review": '<path d="M1 8s2.6-4.5 7-4.5S15 8 15 8s-2.6 4.5-7 4.5S1 8 1 8z"/><circle cx="8" cy="8" r="2"/>',
    "star": '<path d="M8 1.6l1.9 4.2 4.6.4-3.5 3 1.1 4.5L8 11.4 3.9 13.7 5 9.2 1.5 6.2l4.6-.4z"/>',
    "repo": '<path d="M3 2.5h8.5A1.5 1.5 0 0 1 13 4v9H4.5A1.5 1.5 0 0 1 3 11.5z"/><path d="M3 11.5A1.5 1.5 0 0 1 4.5 10H13"/>',
    "contrib": (
        '<circle cx="4" cy="3.5" r="1.8"/><circle cx="4" cy="12.5" r="1.8"/><circle cx="12" cy="6" r="1.8"/>'
        '<path d="M4 5.3v5.4M12 7.8c0 2.6-2.6 2.9-6.2 3.5"/>'
    ),
    "users": (
        '<circle cx="6" cy="5" r="2.5"/><path d="M1.5 13.5c0-2.5 2-4 4.5-4s4.5 1.5 4.5 4"/>'
        '<path d="M10.6 2.9a2.4 2.4 0 0 1 0 4.5M13 9.9c1.3.6 1.9 1.8 1.9 3.6"/>'
    ),
    "fork": (
        '<circle cx="4" cy="3.5" r="1.7"/><circle cx="12" cy="3.5" r="1.7"/><circle cx="8" cy="12.5" r="1.7"/>'
        '<path d="M4 5.2v1.3a1.5 1.5 0 0 0 1.5 1.5h5A1.5 1.5 0 0 0 12 6.5V5.2M8 8v2.8"/>'
    ),
    "flame": '<path d="M8 1.5c.6 2.2 3.8 3.7 3.8 7.2A3.8 3.8 0 0 1 8 12.5a3.8 3.8 0 0 1-3.8-3.8c0-1.6.8-2.6 1.6-3.4.1 1 .6 1.6 1.2 1.9C6.8 5.6 7 3.4 8 1.5z"/>',
    "bolt": '<path d="M9 1.5 3.5 9H8l-1 5.5L12.5 7H8z"/>',
    "calendar": '<rect x="2" y="3" width="12" height="10.5" rx="1.8"/><path d="M2 6.5h12M5.2 1.8v2.4M10.8 1.8v2.4"/>',
}


def icon(name: str, x: float, y: float, size: float, color: str, sw: float = 1.4) -> str:
    s = size / 16
    return (
        f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.3f})" fill="none" stroke="{color}" '
        f'stroke-width="{sw / s:.2f}" stroke-linecap="round" stroke-linejoin="round" color="{color}">'
        f"{ICONS[name]}</g>"
    )


# ---------------------------------------------------------------- shell ----
ANIM_CSS = """
@keyframes rise{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:none}}
@keyframes grow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes growY{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes sweep{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
@keyframes ping{0%{r:3.5;opacity:.9}100%{r:11;opacity:0}}
.rise{animation:rise .7s ease-out both}
.grow{transform-box:fill-box;transform-origin:left center;animation:grow .9s cubic-bezier(.2,.7,.2,1) both}
.growY{transform-box:fill-box;transform-origin:center bottom;animation:growY .8s cubic-bezier(.2,.7,.2,1) both}
.ping{animation:ping 2.4s ease-out infinite}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def open_svg(w: int, h: int, t: dict, title: str, extra_defs: str = "", css: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}" font-family="{SANS}">'
        f"<title>{esc(title)}</title>"
        f"<style>{ANIM_CSS}{css}</style>"
        f"<defs>{extra_defs}</defs>"
    )


def card_shell(w: int, h: int, t: dict, title: str, label: str, right: str = "", defs: str = "") -> str:
    """Opening <svg>, the rounded card, a hairline accent and the card header."""
    uid = f"{t['name']}{zlib.crc32(title.encode()) % 9999}"
    d = (
        f'<linearGradient id="hl{uid}" x1="0" x2="1">'
        f'<stop offset="0" stop-color="{t["c1"]}" stop-opacity="0"/>'
        f'<stop offset=".25" stop-color="{t["c1"]}"/>'
        f'<stop offset=".75" stop-color="{t["c2"]}"/>'
        f'<stop offset="1" stop-color="{t["c2"]}" stop-opacity="0"/></linearGradient>'
    ) + defs
    out = [open_svg(w, h, t, title, d)]
    out.append(
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="16" fill="{t["card"]}" stroke="{t["border"]}"/>'
    )
    out.append(f'<rect x="28" y=".5" width="{w - 56}" height="1.5" fill="url(#hl{uid})" opacity=".9"/>')
    out.append(f'<circle cx="26" cy="28" r="3.5" fill="{t["c1"]}"/>')
    out.append(
        f'<text x="38" y="32" font-family="{MONO}" font-size="11.5" letter-spacing="1.6" '
        f'font-weight="600" fill="{t["muted"]}">{esc(label.upper())}</text>'
    )
    if right:
        out.append(
            f'<text x="{w - 26}" y="32" text-anchor="end" font-family="{MONO}" font-size="11" '
            f'fill="{t["faint"]}">{esc(right)}</text>'
        )
    return "".join(out)


def smooth_path(pts: list[tuple[float, float]], tension: float = 0.5) -> str:
    """Catmull-Rom -> cubic Bezier through all points (no overshoot below 0)."""
    if len(pts) < 2:
        return ""
    d = [f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"]
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) * tension / 3, p1[1] + (p2[1] - p0[1]) * tension / 3)
        c2 = (p2[0] - (p3[0] - p1[0]) * tension / 3, p2[1] - (p3[1] - p1[1]) * tension / 3)
        d.append(f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}")
    return " ".join(d)
