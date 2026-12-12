"""Draws the animated SVGs of the organization profile into profile/assets/.

Usage:
  python scripts/art.py            draw everything from data/metrics.json
  python scripts/art.py --refresh  read the latest repository counts first, then draw

Plain Python, no dependencies. Motion is CSS inside each SVG and respects "reduce motion":
without animation every image is still complete.
"""

import json
import sys
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "profile" / "assets"
DATA = ROOT / "data" / "metrics.json"
# Public totals only. Already collected daily by the founder's profile, so no token is needed here.
METRICS_URL = "https://raw.githubusercontent.com/mathvll/mathvll/main/data/metrics.json"

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
MAGENTA, VIOLET, INDIGO, ORCHID = "#e04bff", "#8b3dff", "#5216d4", "#e29bff"
TEXT, SOFT, MUTED = "#faf6ff", "#d9cdea", "#b6a7c7"

CSS = """
    @keyframes piece { from { transform: translate(var(--x), var(--y)); opacity: 0 } }
    @keyframes rise { from { transform: translateY(14px); opacity: 0 } }
    @keyframes breathe { 50% { opacity: .55 } }
    @keyframes orbit { from { offset-distance: 0% } to { offset-distance: 100% } }
    @keyframes travel { 0% { offset-distance: 0%; opacity: 0 } 8%, 92% { opacity: 1 } 100% { offset-distance: 100%; opacity: 0 } }
    @keyframes roll { from { transform: translateY(var(--from)) } }
    .piece { animation: piece 1.1s cubic-bezier(.2,.8,.2,1) backwards }
    .rise { animation: rise .8s cubic-bezier(.2,.7,.2,1) backwards }
    .breathe { animation: breathe 6s ease-in-out infinite }
    .orbit { offset-rotate: 0deg; animation: orbit linear infinite }
    .packet { opacity: 0; animation: travel cubic-bezier(.45,0,.55,1) infinite }
    .roll { animation: roll 1.8s cubic-bezier(.2,.8,.2,1) backwards }"""
REDUCED = """
    @media (prefers-reduced-motion: reduce) { * { animation: none !important } }"""

ICONS = {
    "heart": '<path d="M12 20s-7.500-4.600-7.500-10A4.300 4.300 0 0 1 12 7.300 4.300 4.300 0 0 1 19.500 10c0 5.400-7.500 10-7.500 10z"/>',
    "follow": '<circle cx="10" cy="8" r="3.600"/><path d="M3.500 20c0-3.600 2.900-5.600 6.500-5.600 1.500 0 2.800.3 3.900.9"/><path d="M18 14v6"/><path d="M15 17h6"/>',
    "play": '<rect x="3.500" y="5" width="17" height="14" rx="3.500"/><path d="M10.200 9.200v5.600l4.600-2.800z" fill="#fff"/>',
    "chat": '<path d="M5 5h14a1.500 1.500 0 0 1 1.500 1.500v8A1.500 1.500 0 0 1 19 16h-7l-4.500 3.500V16H5a1.500 1.500 0 0 1-1.500-1.500v-8A1.500 1.500 0 0 1 5 5z"/>',
    "growth": '<path d="m3 17 6-6 4 4 8-8"/><path d="M15 7h6v6"/>',
    "bag": '<path d="M5.500 8h13l1 12h-15z"/><path d="M9 10V7a3 3 0 0 1 6 0v3"/>',
    "layers": '<path d="m12 3 9 5-9 5-9-5z"/><path d="m3 12.500 9 5 9-5"/>',
    "spark": '<path d="M12 3l1.800 5.200L19 10l-5.200 1.800L12 17l-1.800-5.200L5 10l5.200-1.800z"/><path d="M18.500 16v4"/><path d="M16.500 18h4"/>',
    "card": '<rect x="3" y="5" width="18" height="14" rx="2.500"/><path d="M3 10h18"/><path d="M7 15h4"/>',
    "people": '<circle cx="9" cy="8" r="3.500"/><path d="M3 20c0-3.500 2.700-5.500 6-5.500s6 2 6 5.500"/><path d="M16 5a3.500 3.500 0 0 1 0 6.500"/><path d="M18 15c2 .7 3 2.500 3 5"/>',
    "pulse": '<path d="M3 12h4l3-8 4 16 3-8h4"/>',
    "check": '<path d="M12 3 4.500 6v5.500c0 4.600 3.200 8.400 7.500 9.500 4.300-1.100 7.500-4.900 7.500-9.500V6z"/><path d="m9 12 2 2 4-4"/>',
    "bars": '<path d="M5 20V11"/><path d="M12 20V4"/><path d="M19 20v-6"/>',
    "route": '<circle cx="5.500" cy="18" r="2.500"/><circle cx="18.500" cy="6" r="2.500"/><path d="M8 18h7a3.500 3.500 0 0 0 0-7H9a3.500 3.500 0 0 1 0-7h7" transform="translate(0 1)"/>',
}


def n(value: float) -> str:
    return f"{value:.1f}".rstrip("0").rstrip(".")


def text(x, y, content, size, *, fill=TEXT, weight=400, anchor="start", family=SANS, extra="") -> str:
    return (f'<text x="{n(x)}" y="{n(y)}" font-family="{family}" font-size="{n(size)}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{" " + extra if extra else ""}>{escape(content)}</text>')


def document(width, height, title, desc, body, *, css="", defs="", radius=22) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="t d">
  <title id="t">{escape(title)}</title>
  <desc id="d">{escape(desc)}</desc>
  <style>{CSS}{css}{REDUCED}
  </style>
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b0730"/><stop offset="1" stop-color="#0a0214"/></linearGradient>
    <radialGradient id="glowA"><stop offset="0" stop-color="{MAGENTA}" stop-opacity=".34"/><stop offset="1" stop-color="{MAGENTA}" stop-opacity="0"/></radialGradient>
    <radialGradient id="glowB"><stop offset="0" stop-color="{INDIGO}" stop-opacity=".62"/><stop offset="1" stop-color="{INDIGO}" stop-opacity="0"/></radialGradient>
    <linearGradient id="tile" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MAGENTA}"/><stop offset="1" stop-color="{INDIGO}"/></linearGradient>
    <linearGradient id="brand" gradientUnits="userSpaceOnUse" x1="150" y1="85" x2="300" y2="376"><stop offset="0" stop-color="#ea55ff"/><stop offset=".5" stop-color="#9a2cff"/><stop offset="1" stop-color="#4a10d6"/></linearGradient>
    <clipPath id="frame"><rect width="{width}" height="{height}" rx="{radius}"/></clipPath>{defs}
  </defs>
  <g clip-path="url(#frame)">
    <rect width="{width}" height="{height}" fill="url(#bg)"/>
{body}
  </g>
  <rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{radius - .5}" fill="none" stroke="#fff" stroke-opacity=".1"/>
</svg>
"""


def icon_tile(cx, cy, size, icon) -> str:
    scale = size / 38
    return (f'<rect x="{n(cx - size / 2)}" y="{n(cy - size / 2)}" width="{n(size)}" height="{n(size)}" rx="{n(size * .28)}" fill="url(#tile)"/>'
            f'<g transform="translate({n(cx - 12 * scale)} {n(cy - 12 * scale)}) scale({scale:.2f})" fill="none" stroke="#fff" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[icon]}</g>')


def mark(cx, cy, scale, *, animated=True) -> str:
    """The HyppeSocial monogram, redrawn as vectors from the 460x460 logo. Each piece slides into place."""
    pieces = [
        ("-70px", "0px", 0, '<rect x="100" y="85" width="68" height="291" rx="6" fill="url(#brand)"/>'),
        ("0px", "-60px", .35, '<path d="M280 85H286C340 88 374 130 374 190V272C374 330 352 368 319 376V172C319 158 312 153 298 153H280Q274 153 274 147V91Q274 85 280 85Z" fill="url(#brand)"/>'),
        ("-40px", "0px", .7, '<path d="M168 209H312C285 214 288 262 245 265H168Z" fill="url(#brand)"/><path d="M319 209V265H245C288 262 285 214 312 209Z" fill="#2c0a86"/>'),
        ("0px", "60px", .9, '<rect x="258" y="287" width="43" height="89" rx="5" fill="url(#brand)"/>'),
    ]
    body = "".join(f'<g class="piece" style="--x:{x};--y:{y};animation-delay:{delay}s">{shape}</g>' if animated else shape for x, y, delay, shape in pieces)
    return f'<g transform="translate({n(cx)} {n(cy)}) scale({scale}) translate(-237 -230.5)">{body}</g>'


def ring(cx, cy, r) -> str:
    return f"M{n(cx)} {n(cy - r)}A{n(r)} {n(r)} 0 1 1 {n(cx)} {n(cy + r)}A{n(r)} {n(r)} 0 1 1 {n(cx)} {n(cy - r)}"


def orbit(cx, cy, r, icons, size, seconds, *, reverse=False) -> str:
    path = ring(cx, cy, r)
    out = [f'<path d="{path}" fill="none" stroke="{ORCHID}" stroke-opacity=".28" stroke-width="1.5" stroke-dasharray="2 8" stroke-linecap="round"/>']
    for i, icon in enumerate(icons):
        share = i / len(icons)
        direction = ";animation-direction:reverse" if reverse else ""
        # With motion off, offset-distance keeps each icon at its place on the ring.
        out.append(f'<g class="orbit" style="offset-path:path(\'{path}\');offset-distance:{share:.0%};animation-duration:{seconds}s;animation-delay:{-seconds * share:.1f}s{direction}">{icon_tile(0, 0, size, icon)}</g>')
    return "".join(out)


def typing(x, y, phrases, size) -> tuple[str, str, str]:
    char, cycle, share = size * .6, 4.5 * len(phrases), 100 / len(phrases)
    css, defs, body = "", "", ""
    for i, phrase in enumerate(phrases):
        width, steps, start = len(phrase) * char, len(phrase), i * share
        a, b, c, d = (start + share * k for k in (.04, .36, .84, .97))
        css += f"""
    @keyframes type{i} {{ 0%, {a:.2f}% {{ transform: translateX({-width:.1f}px); animation-timing-function: steps({steps}) }} {b:.2f}%, {c:.2f}% {{ transform: translateX(0); animation-timing-function: steps({steps}) }} {d:.2f}%, 100% {{ transform: translateX({-width:.1f}px) }} }}
    @keyframes show{i} {{ 0%, {start:.2f}% {{ opacity: 0 }} {start + .01:.2f}%, {start + share - .02:.2f}% {{ opacity: 1 }} {min(start + share, 100):.2f}%, 100% {{ opacity: 0 }} }}
    .type{i} {{ animation: type{i} {cycle}s infinite }} .show{i} {{ opacity: {int(i == 0)}; animation: show{i} {cycle}s step-end infinite }}"""
        defs += f'\n    <clipPath id="type{i}"><rect class="type{i}" x="{n(x)}" y="{n(y - size * 1.1)}" width="{n(width)}" height="{n(size * 1.6)}"/></clipPath>'
        line = text(x, y, phrase, size, fill="#f0e2ff", family=MONO, extra=f'textLength="{n(width)}" lengthAdjust="spacingAndGlyphs"')
        body += (f'<g class="show{i}"><g clip-path="url(#type{i})">{line}</g>'
                 f'<rect class="type{i}" x="{n(x + width + 5)}" y="{n(y - size * .86)}" width="{n(size * .5)}" height="{n(size * 1.1)}" rx="1.5" fill="{MAGENTA}"/></g>')
    return css, defs, body


def hero(mobile: bool) -> str:
    phrases = ["social media growth", "creator tools", "digital commerce"]
    if mobile:
        width, height, left, cx, cy, scale = 720, 960, 48, 360, 660, .64
        name_y, name_size, tag_y, tag_size, type_y, type_size, rings, chip = 126, 92, 186, 30, 316, 30, (162, 250), 62
        lines = ["Digital products and services for the", "creator economy and online businesses"]
    else:
        width, height, left, cx, cy, scale = 1280, 560, 64, 972, 280, .56
        name_y, name_size, tag_y, tag_size, type_y, type_size, rings, chip = 232, 92, 290, 27, 414, 26, (148, 228), 52
        lines = ["Digital products and services for the", "creator economy and online businesses"]
    css, defs, typed = typing(left + 34, type_y, phrases, type_size)
    body = "\n".join([
        f'<ellipse class="breathe" cx="{cx}" cy="{cy}" rx="{n(rings[1] * 1.9)}" ry="{n(rings[1] * 1.6)}" fill="url(#glowB)"/>',
        f'<ellipse cx="{cx - 60}" cy="{cy - 90}" rx="{n(rings[1] * 1.3)}" ry="{n(rings[1] * 1.1)}" fill="url(#glowA)"/>',
        orbit(cx, cy, rings[1], ["heart", "follow", "play", "chat"], chip, 48),
        orbit(cx, cy, rings[0], ["growth", "bag"], chip * .84, 34, reverse=True),
        mark(cx, cy, scale),
        '<g class="rise">' + text(left - 4, name_y, "HyppeSocial", name_size, weight=800, extra='letter-spacing="-3"') + "</g>",
        '<g class="rise" style="animation-delay:.15s">' + "".join(text(left, tag_y + i * tag_size * 1.4, line, tag_size, fill=SOFT) for i, line in enumerate(lines)) + "</g>",
        text(left, type_y, "›", type_size, fill=MAGENTA, weight=700, family=MONO), typed,
    ])
    return document(width, height, "HyppeSocial", f"{' '.join(lines)}. Focused on {', '.join(phrases)}.", body, css=css, defs=defs)


SECTIONS = [
    ("what-we-do", "What we do", "Services, products and technology for growing online", "Services, products, technology", "spark"),
    ("how-it-works", "How it works", "From picking a service to following the order", "From service to order", "route"),
    ("building", "What we're building", "Where our engineering has been focused lately", "Our current focus", "layers"),
    ("numbers", "By the numbers", "Our stores and our code", "Our stores and our code", "bars"),
]


def section(title, subtitle, icon, mobile) -> str:
    width, height = (720, 168) if mobile else (1280, 150)
    size, label, left, tile = (50, 30, 32, 96) if mobile else (42, 22, 40, 78)
    gx, fade = (660, .3) if mobile else (1150, .7)
    mid, x = height / 2, left + tile + 28
    body = "\n".join([
        f'<ellipse cx="90" cy="{n(mid)}" rx="480" ry="190" fill="url(#glowB)"/>',
        f'<g opacity="{fade}"><ellipse cx="{gx}" cy="{n(mid)}" rx="230" ry="150" fill="url(#glowA)"/>'
        + "".join(f'<path d="{ring(gx, mid, r)}" fill="none" stroke="{ORCHID}" stroke-opacity="{.5 - i * .1:.1f}" stroke-dasharray="2 8" stroke-linecap="round"/>' for i, r in enumerate((62, 96, 130)))
        + "".join(f'<circle class="orbit" r="{5 - i}" fill="{color}" style="offset-path:path(\'{ring(gx, mid, r)}\');offset-distance:{20 + i * 30}%;animation-duration:{14 + i * 7}s;animation-delay:-{i * 5}s"/>'
                  for i, (r, color) in enumerate(((62, MAGENTA), (96, ORCHID), (130, "#fff"))))
        + ("" if mobile else mark(gx, mid, .25, animated=False)) + "</g>",
        f'<rect width="6" height="{height}" fill="url(#tile)"/>',
        icon_tile(left + tile / 2, mid, tile, icon),
        text(x, mid + size * .05, title, size, weight=800, extra='letter-spacing="-0.8"'),
        text(x + 1, mid + size * .05 + label * 1.5, subtitle, label, fill=MUTED),
    ])
    return document(width, height, title, subtitle, body)


def panel(x, y, w, h) -> str:
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" rx="18" fill="#1c0b30" stroke="{ORCHID}" stroke-opacity=".3"/>'


GLOWS = ('<ellipse cx="12%" cy="0%" rx="60%" ry="95%" fill="url(#glowB)"/>'
         '<ellipse cx="92%" cy="100%" rx="50%" ry="90%" fill="url(#glowA)" opacity=".6"/>')
SERVICES = [
    ("growth", "Growth services", ["Social media growth for", "creators, brands and", "businesses"]),
    ("bag", "Products and tools", ["Software that improves how", "online services are", "delivered and managed"]),
    ("spark", "Technology", ["Exploring analytics,", "automation and platform", "capabilities"]),
]
BUILDING = [
    ("card", "Payments", ["Step-by-step checkout", "with several ways to pay"]),
    ("people", "CRM", ["Orders, customers and email", "campaigns in one place"]),
    ("pulse", "Metrics API", ["Social media data with", "caching and monitoring"]),
    ("check", "Quality", ["Automated tests and", "service monitoring"]),
]
STEPS = [("Choose", "your service"), ("Enter", "your details"), ("Pay", "at checkout"), ("Follow", "your order")]


def services(mobile: bool) -> str:
    parts = [GLOWS]
    if mobile:
        width, height, size = 720, 686, 27
        for i, (icon, name, lines) in enumerate(SERVICES):
            y = 36 + i * 208
            parts.append(f'<g class="rise" style="animation-delay:{i * .12:.2f}s">{panel(36, y, 648, 194)}{icon_tile(104, y + 97, 88, icon)}'
                         + text(176, y + 56, name, 34, weight=750) + "".join(text(176, y + 96 + k * 35, line, size, fill=SOFT) for k, line in enumerate(lines)) + "</g>")
    else:
        width, height, size = 1280, 318, 22
        for i, (icon, name, lines) in enumerate(SERVICES):
            x = 40 + i * 406
            parts.append(f'<g class="rise" style="animation-delay:{i * .12:.2f}s">{panel(x, 40, 388, 238)}{icon_tile(x + 56, 96, 56, icon)}'
                         + text(x + 102, 106, name, 28, weight=750) + "".join(text(x + 30, 168 + k * 33, line, size, fill=SOFT) for k, line in enumerate(lines)) + "</g>")
    return document(width, height, "What we do", "; ".join(f"{name}: {' '.join(lines)}" for _, name, lines in SERVICES), "\n".join(parts))


def building(mobile: bool) -> str:
    if mobile:
        width, height, w, h, size = 720, 796, 648, 166, 27
        spots = [(36, 40 + i * 184) for i in range(4)]
    else:
        width, height, w, h, size = 1280, 372, 590, 136, 22
        spots = [(40 + (i % 2) * 610, 40 + (i // 2) * 156) for i in range(4)]
    parts, tile = [GLOWS], h - 68
    for i, ((x, y), (icon, name, lines)) in enumerate(zip(spots, BUILDING)):
        left = x + 28 + tile + 26
        parts.append(f'<g class="rise" style="animation-delay:{i * .12:.2f}s">{panel(x, y, w, h)}{icon_tile(x + 28 + tile / 2, y + h / 2, tile, icon)}'
                     + text(left, y + h / 2 - size * .95, name, size * 1.25, weight=750)
                     + "".join(text(left, y + h / 2 + size * (.55 + k * 1.35), line, size, fill=SOFT) for k, line in enumerate(lines)) + "</g>")
    return document(width, height, "What we're building", "; ".join(f"{name}: {' '.join(lines)}" for _, name, lines in BUILDING), "\n".join(parts))


def steps(mobile: bool) -> str:
    parts = [GLOWS]
    if mobile:
        width, height, r = 720, 640, 40
        spots = [(92, 92 + i * 138) for i in range(4)]
    else:
        width, height, r = 1280, 284, 36
        spots = [(160 + i * 320, 88) for i in range(4)]
    path = f"M{spots[0][0]} {spots[0][1]}L{spots[-1][0]} {spots[-1][1]}"
    parts.append(f'<path d="{path}" stroke="{ORCHID}" stroke-opacity=".5" stroke-width="2" stroke-dasharray="4 8" stroke-linecap="round"/>')
    parts += [f'<circle class="packet" r="6" fill="#fff" style="offset-path:path(\'{path}\');animation-duration:6s;animation-delay:{i * 2}s"/>' for i in range(3)]
    for i, ((x, y), (first, second)) in enumerate(zip(spots, STEPS)):
        parts.append(f'<g class="rise" style="animation-delay:{i * .15:.2f}s"><circle cx="{x}" cy="{y}" r="{r}" fill="url(#tile)" stroke="#12041f" stroke-width="8"/>'
                     + text(x, y + r * .33, str(i + 1), r * .95, weight=800, anchor="middle")
                     + (text(x + 76, y - 2, first, 36, weight=750) + text(x + 76, y + 36, second, 28, fill=SOFT) if mobile else
                        text(x, y + 84, first, 29, weight=750, anchor="middle") + text(x, y + 116, second, 23, fill=SOFT, anchor="middle")) + "</g>")
    note = "We never ask for your social media password"
    if mobile:
        parts.append(text(width / 2, height - 34, note, 26, fill="#f0d9ff", weight=600, anchor="middle"))
    else:
        parts.append(text(width / 2, height - 30, note, 22, fill="#f0d9ff", weight=600, anchor="middle"))
    return document(width, height, "How it works", "; ".join(f"{i + 1}. {a} {b}" for i, (a, b) in enumerate(STEPS)) + f". {note}.", "\n".join(parts))


def odometer(x, y, value, size, index) -> str:
    out, line = [], size * 1.2
    for k, char in enumerate(value):
        digit, cx = int(char), x + (k + .5) * size * .62
        column = "".join(text(cx, y + (d - digit) * line, str(d), size, weight=800, anchor="middle") for d in range(digit + 1))
        out.append(f'<g class="roll" style="--from:{digit * line:.1f}px;animation-delay:{index * .12 + k * .1:.2f}s">{column}</g>')
    return f'<g clip-path="url(#digits{index})">{"".join(out)}</g>'


def numbers(metrics: dict, mobile: bool) -> str:
    items = [
        ("20", "K+", "customers in 2025", "across our stores"),
        (str(metrics["total"]), "", "repositories", "public and private, forks not counted"),
        (str(metrics["active"]), "", "active right now", f"pushed in the last {metrics['activeDays']} days"),
    ]
    if mobile:
        width, height, size, label, small = 720, 664, 100, 31, 25
        spots = [(48, 124 + i * 196) for i in range(3)]
    else:
        width, height, size, label, small = 1280, 248, 92, 25, 20
        spots = [(56 + i * 410, 118) for i in range(3)]
    defs, parts = "", [GLOWS]
    for i, ((x, y), (value, unit, name, detail)) in enumerate(zip(spots, items)):
        defs += f'\n    <clipPath id="digits{i}"><rect x="{x - 4}" y="{n(y - size * .92)}" width="300" height="{n(size * 1.06)}"/></clipPath>'
        parts += [odometer(x, y, value, size, i),
                  text(x + len(value) * size * .62 + 6, y, unit, size * .55, fill=ORCHID, weight=750) if unit else "",
                  text(x + 2, y + label * 1.7, name, label, weight=650), text(x + 2, y + label * 1.7 + small * 1.55, detail, small, fill=MUTED)]
    updated = date.fromisoformat(metrics["updatedAt"])
    parts.append(text(width - (48 if mobile else 56), height - 20, f"Updated {updated:%b} {updated.day}, {updated.year}", small - 3, fill="#a596b8", anchor="end"))
    return document(width, height, "By the numbers", "; ".join(f"{v}{u} {name} {detail}" for v, u, name, detail in items), "\n".join(parts), defs=defs)


def refresh() -> None:
    request = urllib.request.Request(METRICS_URL, headers={"User-Agent": "org-profile"})
    with urllib.request.urlopen(request, timeout=30) as response:
        source = json.load(response)
    org = source["org"]
    data = {"total": int(org["total"]), "active": int(org["active"]), "activeDays": int(source["activeDays"]),
            "updatedAt": date.fromisoformat(org["updatedAt"]).isoformat()}
    DATA.parent.mkdir(exist_ok=True)
    DATA.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    if "--refresh" in sys.argv:
        refresh()
    metrics = json.loads(DATA.read_text(encoding="utf-8"))
    ASSETS.mkdir(parents=True, exist_ok=True)
    for suffix, mobile in (("", False), ("-mobile", True)):
        files = {"hero": hero(mobile), "services": services(mobile), "steps": steps(mobile), "building": building(mobile), "numbers": numbers(metrics, mobile)}
        for slug, title, subtitle, short, icon in SECTIONS:
            files[f"section-{slug}"] = section(title, short if mobile else subtitle, icon, mobile)
        for name, svg in files.items():
            (ASSETS / f"{name}{suffix}.svg").write_text(svg, encoding="utf-8")
    print(f"{len(list(ASSETS.glob('*.svg')))} SVGs in {ASSETS.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
